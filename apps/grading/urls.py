from django.urls import path
from . import views

app_name = "grading"

urlpatterns = [
    path("entry/", views.admin_grade_entry_view, name="admin_grade_entry"),
    path("rules/", views.admin_grade_rules_view, name="admin_grade_rules"),
]
