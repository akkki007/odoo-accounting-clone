import logging

from django.db import connections
from rest_framework_simplejwt.tokens import AccessToken

from accounting.thread_local import clear_current_db_alias, set_current_db_alias

logger = logging.getLogger(__name__)

# Paths that don't require company context
EXEMPT_PATHS = [
    '/api/auth/verify-company/',
    '/api/auth/create-company/',
    '/api/auth/login/',
    '/api/auth/logout/',
    '/api/auth/token/',
    '/api/auth/token/refresh/',
    '/admin/',
]


class DatabaseRoutingMiddleware:
    """
    Extracts company_code from JWT token and configures
    the database connection for the current request.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Skip for exempt paths
        if any(request.path.startswith(path) for path in EXEMPT_PATHS):
            return self.get_response(request)

        # Extract JWT from Authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if auth_header.startswith('Bearer '):
            token_str = auth_header.split(' ', 1)[1]
            try:
                token = AccessToken(token_str)
                company_code = token.get('company_code')
                if company_code:
                    self._setup_company_db(company_code)
            except Exception as e:
                logger.debug(f"Could not extract company from token: {e}")

        try:
            response = self.get_response(request)
        finally:
            clear_current_db_alias()

        return response

    def _setup_company_db(self, company_code):
        """Look up the company database route and configure the connection."""
        from accounting.models import CompanyDatabaseRoute

        db_alias = f'company_{company_code}'

        # Check if already configured
        if db_alias in connections.databases:
            set_current_db_alias(db_alias)
            return

        try:
            route = CompanyDatabaseRoute.objects.using('routes').get(
                company_code=company_code
            )
            connections.databases[db_alias] = {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': route.db_name,
                'USER': route.db_user,
                'PASSWORD': route.db_password,
                'HOST': route.db_host,
                'PORT': route.db_port,
                'ATOMIC_REQUESTS': False,
                'AUTOCOMMIT': True,
                'CONN_MAX_AGE': 600,
                'CONN_HEALTH_CHECKS': False,
                'OPTIONS': {},
                'TIME_ZONE': None,
            }
            set_current_db_alias(db_alias)
        except CompanyDatabaseRoute.DoesNotExist:
            logger.warning(f"No database route for company: {company_code}")
        except Exception as e:
            logger.error(f"Error setting up company DB for {company_code}: {e}")
