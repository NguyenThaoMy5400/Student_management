from django.urls import path
from . import views

app_name = "academics"

urlpatterns = [
    # Admin management pages
    path("majors/", views.admin_majors_view, name="admin_majors"),
    path("students/", views.admin_students_view, name="admin_students"),
    path("lecturers/", views.admin_lecturers_view, name="admin_lecturers"),
    path("subjects/", views.admin_subjects_view, name="admin_subjects"),
    path("subjects/<int:subject_id>/roster/", views.admin_subject_roster_view, name="admin_subject_roster"),
    # Student Portal pages
    path("student/", views.student_home_view, name="student_home"),
    path("student/profile/", views.student_profile_view, name="student_profile"),
    path("student/results/", views.student_transcript_view, name="student_transcript"),
    path("student/change-password/", views.student_change_password_view, name="student_change_password"),
    path("student/support/", views.student_support_view, name="student_support"),
    # Lecturer Portal pages
    path("lecturer/", views.lecturer_home_view, name="lecturer_home"),
    path("lecturer/profile/", views.lecturer_profile_view, name="lecturer_profile"),
    path("lecturer/subjects/", views.lecturer_subjects_view, name="lecturer_subjects"),
    path("lecturer/grading/", views.lecturer_grade_entry_view, name="lecturer_grade_entry"),
    path("lecturer/reports/", views.lecturer_reports_view, name="lecturer_reports"),
    path("lecturer/change-password/", views.lecturer_change_password_view, name="lecturer_change_password"),
]
