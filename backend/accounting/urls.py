from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from accounting import views
from accounting.authentication import CustomTokenObtainPairView

router = DefaultRouter()
router.register(r'companies', views.CompanyViewSet)
router.register(r'branches', views.BranchViewSet)
router.register(r'users', views.UserViewSet)
router.register(r'parties', views.PartyViewSet)
router.register(r'fiscal-years', views.FiscalYearViewSet)
router.register(r'account-types', views.AccountTypeViewSet)
router.register(r'chart-of-accounts', views.ChartOfAccountsViewSet)
router.register(r'journals', views.JournalViewSet)
router.register(r'journal-entries', views.JournalEntryViewSet)

urlpatterns = [
    # Auth
    path('auth/verify-company/', views.verify_company, name='verify-company'),
    path('auth/login/', views.login_view, name='login'),
    path('auth/logout/', views.logout_view, name='logout'),
    path('auth/create-company/', views.create_company, name='create-company'),
    path('auth/token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Reports
    path('reports/trial-balance/', views.trial_balance, name='trial-balance'),
    path('reports/profit-loss/', views.profit_loss, name='profit-loss'),
    path('reports/balance-sheet/', views.balance_sheet, name='balance-sheet'),
    path('reports/general-ledger/', views.general_ledger, name='general-ledger'),
    path('reports/day-book/', views.day_book, name='day-book'),
    path('reports/account-balances/', views.account_balances, name='account-balances'),

    # DRF router
    path('', include(router.urls)),
]
