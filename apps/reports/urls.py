from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path("dashboard/", views.admin_dashboard_view, name="admin_dashboard"),
    path("analytics/", views.admin_reports_view, name="admin_reports"),
]
