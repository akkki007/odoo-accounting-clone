from accounting.thread_local import get_current_db_alias


class CompanyDatabaseRouter:
    """
    Routes models to the correct database based on app label and thread-local state.

    - CompanyDatabaseRoute model → 'routes' database
    - All other accounting models → thread-local company database
    - Everything else (auth, contenttypes, admin, sessions) → 'default' database
    """

    route_app_label = 'accounting'

    # Models that live in the 'routes' database
    routes_db_models = {'companydatabaseroute'}

    def _get_db(self, model):
        if model._meta.app_label == self.route_app_label:
            if model._meta.model_name in self.routes_db_models:
                return 'routes'
            return get_current_db_alias()
        return None

    def db_for_read(self, model, **hints):
        return self._get_db(model)

    def db_for_write(self, model, **hints):
        return self._get_db(model)

    def allow_relation(self, obj1, obj2, **hints):
        # Allow relations between models in the same app
        if (obj1._meta.app_label == self.route_app_label and
                obj2._meta.app_label == self.route_app_label):
            return True
        return None

    # Apps that must also exist in company databases (User depends on auth tables)
    company_db_apps = {'accounting', 'auth', 'contenttypes', 'admin', 'sessions'}

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label == self.route_app_label:
            if model_name and model_name in self.routes_db_models:
                return db == 'routes'
            # Accounting models migrate on default and any company_* database
            if db == 'routes':
                return False
            return True

        # Auth/contenttypes/admin/sessions need to exist in company DBs too
        # (User extends AbstractUser which needs auth_group, auth_permission, etc.)
        if app_label in self.company_db_apps:
            if db == 'routes':
                return False
            return True

        # All other apps only on 'default'
        if db == 'default':
            return True
        return False
