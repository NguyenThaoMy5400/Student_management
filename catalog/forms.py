from django import forms

from .models import ClassRoom, Department, Student, Subject


class BootstrapFormMixin:
    """Apply Bootstrap 5 classes to all form fields."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
            existing = field.widget.attrs.get('class', '')
            field.widget.attrs['class'] = f'{existing} {css}'.strip()


class DepartmentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = ['dept_code', 'dept_name']


class SubjectForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['subject_code', 'subject_name', 'credits', 'department']
        widgets = {
            'subject_code': forms.TextInput(attrs={'placeholder': 'VD: IT333'}),
        }
        help_texts = {
            'subject_code': 'Đúng 2 chữ cái in hoa + 3 chữ số (VD: IT333, EC101).',
        }


class ClassRoomForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ClassRoom
        fields = ['subject', 'class_code', 'class_name']
        widgets = {
            'class_code': forms.TextInput(attrs={'placeholder': 'VD: IT333.1'}),
            'class_name': forms.TextInput(attrs={'placeholder': 'VD: congngheweb.1'}),
        }


class StudentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Student
        fields = ['student_code', 'full_name', 'birth_date', 'gender', 'email', 'department']
        widgets = {
            'student_code': forms.TextInput(attrs={'placeholder': 'VD: A48140'}),
            'birth_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }
        help_texts = {
            'student_code': 'Gồm 6 ký tự: chữ A ở đầu + 5 chữ số (VD: A48140).',
        }
