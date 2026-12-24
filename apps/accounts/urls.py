from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.home_redirect_view, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("accounts/manage/", views.admin_accounts_view, name="admin_accounts"),
]
