from django.shortcuts import get_object_or_404, render
from apps.accounts.permissions import admin_required, lecturer_required, student_required
from .models import LecturerProfile, Major, Subject


@admin_required
def admin_majors_view(request):
    return render(request, "academics/admin_majors.html", {"active_menu": "majors"})


@admin_required
def admin_students_view(request):
    majors = Major.objects.filter(is_active=True).order_by("code")
    return render(
        request,
        "academics/admin_students.html",
        {"active_menu": "students", "majors": majors},
    )


@admin_required
def admin_lecturers_view(request):
    majors = Major.objects.filter(is_active=True).order_by("code")
    return render(
        request,
        "academics/admin_lecturers.html",
        {
            "active_menu": "lecturers",
            "majors": majors,
            "degree_choices": LecturerProfile.Degree.choices,
        },
    )


@admin_required
def admin_subjects_view(request):
    majors = Major.objects.filter(is_active=True).order_by("code")
    lecturers = LecturerProfile.objects.filter(is_active=True).order_by("lecturer_code")
    all_lecturers = LecturerProfile.objects.order_by("lecturer_code")
    return render(
        request,
        "academics/admin_subjects.html",
        {
            "active_menu": "subjects",
            "majors": majors,
            "lecturers": lecturers,
            "all_lecturers": all_lecturers,
        },
    )


@admin_required
def admin_subject_roster_view(request, subject_id):
    subject = get_object_or_404(Subject.objects.select_related("major"), pk=subject_id)
    subjects = Subject.objects.select_related("major").order_by("code")
    return render(
        request,
        "academics/admin_subject_roster.html",
        {
            "active_menu": "subjects",
            "subject": subject,
            "subjects": subjects,
        },
    )


@student_required
def student_home_view(request):
    profile = getattr(request.user, "student_profile", None)
    return render(
        request,
        "student/home.html",
        {"active_menu": "home", "profile": profile},
    )


@student_required
def student_profile_view(request):
    profile = getattr(request.user, "student_profile", None)
    return render(
        request,
        "student/profile.html",
        {"active_menu": "profile", "profile": profile},
    )


@student_required
def student_transcript_view(request):
    profile = getattr(request.user, "student_profile", None)
    return render(
        request,
        "student/transcript.html",
        {"active_menu": "transcript", "profile": profile},
    )


@student_required
def student_change_password_view(request):
    profile = getattr(request.user, "student_profile", None)
    return render(
        request,
        "student/change_password.html",
        {"active_menu": "password", "profile": profile},
    )


@student_required
def student_support_view(request):
    profile = getattr(request.user, "student_profile", None)
    return render(
        request,
        "student/support.html",
        {"active_menu": "support", "profile": profile},
    )


# Lecturer Portal Views
@lecturer_required
def lecturer_home_view(request):
    profile = getattr(request.user, "lecturer_profile", None)
    return render(
        request,
        "lecturer/home.html",
        {"active_menu": "home", "profile": profile},
    )


@lecturer_required
def lecturer_profile_view(request):
    profile = getattr(request.user, "lecturer_profile", None)
    return render(
        request,
        "lecturer/profile.html",
        {"active_menu": "profile", "profile": profile},
    )


@lecturer_required
def lecturer_subjects_view(request):
    profile = getattr(request.user, "lecturer_profile", None)
    subjects = (
        Subject.objects.filter(lecturer=profile).select_related("major").order_by("code")
        if profile
        else Subject.objects.none()
    )
    return render(
        request,
        "lecturer/subjects.html",
        {"active_menu": "subjects", "profile": profile, "subjects": subjects},
    )


@lecturer_required
def lecturer_grade_entry_view(request):
    profile = getattr(request.user, "lecturer_profile", None)
    subjects = (
        Subject.objects.filter(lecturer=profile).select_related("major").order_by("code")
        if profile
        else Subject.objects.none()
    )
    selected_subject_id = request.GET.get("subject_id")
    if not selected_subject_id and subjects.exists():
        selected_subject_id = str(subjects.first().id)
    return render(
        request,
        "lecturer/grade_entry.html",
        {
            "active_menu": "grading",
            "profile": profile,
            "subjects": subjects,
            "selected_subject_id": selected_subject_id or "",
        },
    )


@lecturer_required
def lecturer_reports_view(request):
    profile = getattr(request.user, "lecturer_profile", None)
    subjects = (
        Subject.objects.filter(lecturer=profile).select_related("major").order_by("code")
        if profile
        else Subject.objects.none()
    )
    selected_subject_id = request.GET.get("subject_id")
    if not selected_subject_id and subjects.exists():
        selected_subject_id = str(subjects.first().id)
    return render(
        request,
        "lecturer/reports.html",
        {
            "active_menu": "reports",
            "profile": profile,
            "subjects": subjects,
            "selected_subject_id": selected_subject_id or "",
        },
    )


@lecturer_required
def lecturer_change_password_view(request):
    profile = getattr(request.user, "lecturer_profile", None)
    return render(
        request,
        "lecturer/change_password.html",
        {"active_menu": "password", "profile": profile},
    )
