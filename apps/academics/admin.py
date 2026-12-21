from django.contrib import admin
from .models import Enrollment, LecturerProfile, Major, StudentProfile, Subject


@admin.register(Major)
class MajorAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "is_active", "created_at")
    search_fields = ("code", "name")


@admin.register(LecturerProfile)
class LecturerProfileAdmin(admin.ModelAdmin):
    list_display = ("lecturer_code", "full_name", "degree", "department", "email", "phone", "is_active")
    list_filter = ("degree", "department", "is_active")
    search_fields = ("lecturer_code", "full_name", "email")


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("student_code", "full_name", "major", "email", "phone", "is_active")
    list_filter = ("major", "is_active", "gender")
    search_fields = ("student_code", "full_name", "email")


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "credits", "major", "lecturer", "is_grade_locked")
    list_filter = ("major", "lecturer", "is_grade_locked")
    search_fields = ("code", "name")


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("subject", "student", "enrolled_at")
    list_filter = ("subject",)
    search_fields = ("student__student_code", "student__full_name", "subject__code")
