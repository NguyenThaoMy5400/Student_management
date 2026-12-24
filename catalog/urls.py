from django.urls import path

from . import views as v

urlpatterns = [
    path('departments/', v.DepartmentList.as_view(), name='department_list'),
    path('departments/add/', v.DepartmentCreate.as_view(), name='department_add'),
    path('departments/<int:pk>/edit/', v.DepartmentUpdate.as_view(), name='department_edit'),
    path('departments/<int:pk>/delete/', v.DepartmentDelete.as_view(), name='department_delete'),
    path('students/', v.StudentList.as_view(), name='student_list'),
    path('students/add/', v.StudentCreate.as_view(), name='student_add'),
    path('students/<int:pk>/edit/', v.StudentUpdate.as_view(), name='student_edit'),
    path('students/<int:pk>/delete/', v.StudentDelete.as_view(), name='student_delete'),
    path('classes/', v.ClassList.as_view(), name='class_list'),
    path('classes/quick-add/', v.ClassQuickAdd.as_view(), name='class_quick_add'),
    path('classes/<int:pk>/students/', v.ClassStudentsView.as_view(), name='class_students'),
    path('classes/add/', v.ClassCreate.as_view(), name='class_add'),
    path('classes/<int:pk>/edit/', v.ClassUpdate.as_view(), name='class_edit'),
    path('classes/<int:pk>/delete/', v.ClassDelete.as_view(), name='class_delete'),
    path('subjects/', v.SubjectList.as_view(), name='subject_list'),
    path('subjects/add/', v.SubjectCreate.as_view(), name='subject_add'),
    path('subjects/<int:pk>/edit/', v.SubjectUpdate.as_view(), name='subject_edit'),
    path('subjects/<int:pk>/delete/', v.SubjectDelete.as_view(), name='subject_delete'),
]
