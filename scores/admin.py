from django.contrib import admin

from .models import Score


@admin.register(Score)
class ScoreAdmin(admin.ModelAdmin):
    list_display = ('student', 'classroom', 'process_score', 'exam_score')
    list_filter = ('classroom__subject__department', 'classroom__subject', 'classroom')
    search_fields = ('student__student_code', 'student__full_name', 'classroom__class_code')
