from django.urls import path
from . import api_views

app_name = "accounts_api"

urlpatterns = [
    path("login/", api_views.LoginAPIView.as_view(), name="login"),
    path("logout/", api_views.LogoutAPIView.as_view(), name="logout"),
    path("me/", api_views.MeAPIView.as_view(), name="me"),
    path("me/change-password/", api_views.ChangePasswordAPIView.as_view(), name="change_password"),
    path("", api_views.AccountListCreateAPIView.as_view(), name="list_create"),
    path("<int:pk>/", api_views.AccountDetailAPIView.as_view(), name="detail"),
    path("<int:pk>/toggle-status/", api_views.AccountToggleStatusAPIView.as_view(), name="toggle_status"),
    path("<int:pk>/reset-password/", api_views.AccountResetPasswordAPIView.as_view(), name="reset_password"),
]
