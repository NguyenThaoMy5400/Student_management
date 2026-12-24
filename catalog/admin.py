from django.contrib import admin

from .models import ClassRoom, Department, Student, Subject


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('dept_code', 'dept_name')
    search_fields = ('dept_code', 'dept_name')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('subject_code', 'subject_name', 'credits', 'department')
    list_filter = ('department',)
    search_fields = ('subject_code', 'subject_name')


@admin.register(ClassRoom)
class ClassRoomAdmin(admin.ModelAdmin):
    list_display = ('class_code', 'class_name', 'subject')
    list_filter = ('subject__department', 'subject')
    search_fields = ('class_code', 'class_name', 'subject__subject_code')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('student_code', 'full_name', 'department', 'gender', 'user')
    list_filter = ('department', 'gender')
    search_fields = ('student_code', 'full_name', 'email')
