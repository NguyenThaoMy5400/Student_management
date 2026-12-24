from django.shortcuts import render
from apps.academics.models import StudentProfile, Subject
from apps.accounts.permissions import admin_required


@admin_required
def admin_dashboard_view(request):
    return render(request, "reports/admin_dashboard.html", {"active_menu": "dashboard"})


@admin_required
def admin_reports_view(request):
    subjects = Subject.objects.order_by("code")
    students = StudentProfile.objects.order_by("student_code")
    return render(
        request,
        "reports/admin_reports.html",
        {
            "active_menu": "reports",
            "subjects": subjects,
            "students": students,
        },
    )
