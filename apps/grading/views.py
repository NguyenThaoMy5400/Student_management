from django.shortcuts import render
from apps.academics.models import Subject
from apps.accounts.permissions import admin_required
from .models import GradeRule


@admin_required
def admin_grade_entry_view(request):
    subjects = Subject.objects.select_related("major").order_by("code")
    selected_subject_id = request.GET.get("subject_id")
    if not selected_subject_id and subjects.exists():
        selected_subject_id = str(subjects.first().id)
    rule = GradeRule.get_active()
    return render(
        request,
        "grading/admin_grade_entry.html",
        {
            "active_menu": "grading",
            "subjects": subjects,
            "selected_subject_id": selected_subject_id or "",
            "rule": rule,
        },
    )


@admin_required
def admin_grade_rules_view(request):
    rule = GradeRule.get_active()
    return render(
        request,
        "grading/admin_grade_rules.html",
        {
            "active_menu": "rules",
            "rule": rule,
        },
    )
