from django.urls import path
from . import api_views

app_name = "grading_api"

urlpatterns = [
    path("rules/", api_views.GradeRuleAPIView.as_view(), name="rules"),
    path("subjects/<int:subject_id>/scores/", api_views.SubjectScoresAPIView.as_view(), name="subject_scores"),
    path("subjects/<int:subject_id>/toggle-lock/", api_views.SubjectToggleLockAPIView.as_view(), name="toggle_lock"),
]
