from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    User,
    Student,
    Lecturer,
    Course,
    Semester,
    CourseSection,
    Enrollment,
    GradingRule,
    GradeScale,
    Gradebook,
    Grade,
    GradeHistory,
    AuditLog,
)


# 1. Quản lý tài khoản người dùng
@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "is_staff",
        "is_active",
    )

    list_filter = (
        "role",
        "is_staff",
        "is_active",
    )

    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name",
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            "Thông tin bổ sung",
            {
                "fields": ("role", "phone"),
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Thông tin bổ sung",
            {
                "fields": ("role", "phone"),
            },
        ),
    )


# 2. Quản lý sinh viên
@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "student_code",
        "user",
        "gender",
        "class_name",
        "enrollment_year",
    )

    search_fields = (
        "student_code",
        "user__username",
        "user__first_name",
        "user__last_name",
        "class_name",
    )

    list_filter = ("gender", "class_name", "enrollment_year")


# 3. Quản lý giảng viên
@admin.register(Lecturer)
class LecturerAdmin(admin.ModelAdmin):
    list_display = (
        "lecturer_code",
        "user",
        "department",
        "academic_title",
    )

    search_fields = (
        "lecturer_code",
        "user__username",
        "user__first_name",
        "user__last_name",
        "department",
    )

    list_filter = ("department",)


# 4. Quản lý môn học
@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "course_code",
        "course_name",
        "credits",
    )

    search_fields = (
        "course_code",
        "course_name",
    )

    list_filter = ("credits",)


# 5. Quản lý học kỳ
@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = (
        "semester_name",
        "academic_year",
        "start_date",
        "end_date",
    )

    search_fields = (
        "semester_name",
        "academic_year",
    )

    list_filter = ("academic_year",)


# 6. Quản lý lớp học phần
@admin.register(CourseSection)
class CourseSectionAdmin(admin.ModelAdmin):
    list_display = (
        "section_code",
        "course",
        "semester",
        "lecturer",
        "capacity",
        "room",
    )

    search_fields = (
        "section_code",
        "course__course_name",
        "course__course_code",
        "lecturer__lecturer_code",
    )

    list_filter = (
        "semester",
        "course",
    )


# 7. Quản lý đăng ký học phần
@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "section",
        "status",
        "enrolled_at",
    )

    search_fields = (
        "student__student_code",
        "section__section_code",
    )

    list_filter = ("status",)


# 8. Quản lý quy tắc tính điểm
@admin.register(GradingRule)
class GradingRuleAdmin(admin.ModelAdmin):
    list_display = (
        "section",
        "process_weight",
        "exam_weight",
    )

    search_fields = ("section__section_code",)


# 9. Quản lý thang điểm
@admin.register(GradeScale)
class GradeScaleAdmin(admin.ModelAdmin):
    list_display = (
        "letter_grade",
        "min_score",
        "max_score",
        "grade_point",
        "is_pass",
    )

    list_filter = ("is_pass",)


# 10. Quản lý bảng điểm
@admin.register(Gradebook)
class GradebookAdmin(admin.ModelAdmin):
    list_display = (
        "section",
        "status",
        "created_at",
        "updated_at",
    )

    search_fields = ("section__section_code",)
    list_filter = ("status",)


# 11. Quản lý điểm sinh viên
@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "section",
        "process_score",
        "exam_score",
        "total_score",
        "letter_grade",
        "grade_point",
        "is_pass",
        "is_published",
    )

    search_fields = (
        "student__student_code",
        "section__section_code",
    )

    list_filter = ("letter_grade", "is_pass", "is_published")


# 12. Quản lý lịch sử điểm
@admin.register(GradeHistory)
class GradeHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "grade",
        "changed_by",
        "changed_at",
    )

    search_fields = (
        "grade__student__student_code",
        "changed_by__username",
    )

    readonly_fields = (
        "grade",
        "changed_by",
        "old_data",
        "new_data",
        "reason",
        "changed_at",
    )


# 13. Quản lý nhật ký hoạt động
@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "action",
        "model_name",
        "object_id",
        "created_at",
    )

    search_fields = (
        "user__username",
        "action",
        "model_name",
        "description",
    )

    list_filter = (
        "action",
        "model_name",
    )

    readonly_fields = (
        "user",
        "action",
        "model_name",
        "object_id",
        "description",
        "ip_address",
        "created_at",
    )