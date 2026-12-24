from django.contrib import admin
from .models import Grade, GradeRule


@admin.register(GradeRule)
class GradeRuleAdmin(admin.ModelAdmin):
    list_display = ("name", "process_weight", "exam_weight", "rounding_decimals", "pass_threshold", "updated_at")


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "process_score", "exam_score", "final_score", "letter_grade", "gpa_4", "is_passed")
    list_filter = ("is_passed", "letter_grade", "enrollment__subject")
    search_fields = ("enrollment__student__student_code", "enrollment__student__full_name")
