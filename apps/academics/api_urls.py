from django.urls import path
from . import api_views

app_name = "academics_api"

urlpatterns = [
    path("majors/", api_views.MajorListCreateAPIView.as_view(), name="major_list_create"),
    path("majors/<int:pk>/", api_views.MajorDetailAPIView.as_view(), name="major_detail"),
    path("students/", api_views.StudentListCreateAPIView.as_view(), name="student_list_create"),
    path("students/<int:pk>/", api_views.StudentDetailAPIView.as_view(), name="student_detail"),
    path("lecturers/", api_views.LecturerListCreateAPIView.as_view(), name="lecturer_list_create"),
    path("lecturers/<int:pk>/", api_views.LecturerDetailAPIView.as_view(), name="lecturer_detail"),
    path("subjects/", api_views.SubjectListCreateAPIView.as_view(), name="subject_list_create"),
    path("subjects/<int:pk>/", api_views.SubjectDetailAPIView.as_view(), name="subject_detail"),
    path(
        "subjects/<int:pk>/assign-lecturer/",
        api_views.SubjectAssignLecturerAPIView.as_view(),
        name="subject_assign_lecturer",
    ),
    path("subjects/<int:pk>/roster/", api_views.SubjectRosterAPIView.as_view(), name="subject_roster"),
    path("subjects/<int:pk>/roster/add/", api_views.SubjectRosterAddAPIView.as_view(), name="subject_roster_add"),
    path(
        "subjects/<int:pk>/roster/remove/<int:student_id>/",
        api_views.SubjectRosterRemoveAPIView.as_view(),
        name="subject_roster_remove",
    ),
    path("me/profile/", api_views.StudentMeProfileAPIView.as_view(), name="me_profile"),
    path("me/curriculum-results/", api_views.StudentCurriculumResultsAPIView.as_view(), name="me_curriculum_results"),
    path("lecturer/me/profile/", api_views.LecturerMeProfileAPIView.as_view(), name="lecturer_me_profile"),
    path("lecturer/me/subjects/", api_views.LecturerMySubjectsAPIView.as_view(), name="lecturer_me_subjects"),
    path(
        "lecturer/subjects/<int:pk>/roster/",
        api_views.LecturerSubjectRosterAPIView.as_view(),
        name="lecturer_subject_roster",
    ),
]
