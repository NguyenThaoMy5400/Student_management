import re
import unicodedata

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def slugify_subject_name(name: str) -> str:
    """Chuyển tên học phần sang dạng viết liền không dấu, chữ thường (VD: 'Công nghệ Web' -> 'congngheweb')."""
    text = name.replace('Đ', 'D').replace('đ', 'd')
    text = unicodedata.normalize('NFKD', text)
    ascii_text = ''.join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r'[^a-z0-9]', '', ascii_text.lower())


class Department(models.Model):
    dept_code = models.CharField('Mã khoa', max_length=20, unique=True)
    dept_name = models.CharField('Tên khoa', max_length=100)

    class Meta:
        db_table = 'departments'
        verbose_name = 'Khoa'
        verbose_name_plural = 'Khoa'
        ordering = ['dept_code']

    def __str__(self):
        return f'{self.dept_code} - {self.dept_name}'


class Subject(models.Model):
    subject_code = models.CharField('Mã học phần', max_length=20, unique=True)
    subject_name = models.CharField('Tên học phần', max_length=100)
    credits = models.PositiveSmallIntegerField(
        'Số tín chỉ',
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        verbose_name='Khoa',
    )

    class Meta:
        db_table = 'subjects'
        verbose_name = 'Môn học'
        verbose_name_plural = 'Môn học'
        ordering = ['subject_code']

    def clean(self):
        super().clean()
        if self.subject_code:
            self.subject_code = self.subject_code.strip().upper()
            if not re.match(r'^[A-Z]{2}\d{3}$', self.subject_code):
                raise ValidationError({
                    'subject_code': (
                        'Mã học phần phải gồm đúng 2 chữ cái in hoa và 3 chữ số '
                        '(ví dụ: IT333, EC101).'
                    )
                })
        if self.pk:
            old = Subject.objects.filter(pk=self.pk).values(
                'department_id', 'subject_code', 'subject_name'
            ).first()
            if old and self.classroom_set.exists():
                if old['department_id'] != self.department_id:
                    raise ValidationError({
                        'department': 'Không thể đổi khoa khi học phần đã có lớp học phần.'
                    })
                if old['subject_code'] != self.subject_code or old['subject_name'] != self.subject_name:
                    raise ValidationError(
                        'Không thể đổi mã hoặc tên học phần khi đã có lớp học phần được tạo.'
                    )

    def __str__(self):
        return f'{self.subject_code} - {self.subject_name}'


class ClassRoom(models.Model):
    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        verbose_name='Học phần',
    )
    class_code = models.CharField('Mã lớp', max_length=30, unique=True)
    class_name = models.CharField('Tên lớp', max_length=100)

    class Meta:
        db_table = 'classes'
        verbose_name = 'Lớp học phần'
        verbose_name_plural = 'Lớp học phần'
        ordering = ['class_code']

    @classmethod
    def next_class_info(cls, subject: Subject) -> tuple[str, str]:
        """Sinh cặp (class_code, class_name) tiếp theo cho học phần (tăng hậu tố +1)."""
        prefix_code = f'{subject.subject_code}.'
        prefix_name = f'{slugify_subject_name(subject.subject_name)}.'
        max_idx = 0
        for code, name in cls.objects.filter(subject=subject).values_list('class_code', 'class_name'):
            for val, pref in ((code, prefix_code), (name, prefix_name)):
                if val.startswith(pref):
                    suffix = val[len(pref):]
                    if suffix.isdigit():
                        max_idx = max(max_idx, int(suffix))
        next_idx = max_idx + 1
        return f'{prefix_code}{next_idx}', f'{prefix_name}{next_idx}'

    def clean(self):
        super().clean()
        if not self.subject_id:
            return
        expected_slug = slugify_subject_name(self.subject.subject_name)
        code_idx = None
        name_idx = None

        if self.class_code:
            m_code = re.match(rf'^{re.escape(self.subject.subject_code)}\.(\d+)$', self.class_code)
            if not m_code:
                raise ValidationError({
                    'class_code': (
                        f'Mã lớp phải theo định dạng {self.subject.subject_code}.<số> '
                        f'(ví dụ: {self.subject.subject_code}.1).'
                    )
                })
            code_idx = m_code.group(1)

        if self.class_name:
            m_name = re.match(rf'^{re.escape(expected_slug)}\.(\d+)$', self.class_name)
            if not m_name:
                raise ValidationError({
                    'class_name': (
                        f'Tên lớp phải theo định dạng {expected_slug}.<số> '
                        f'(ví dụ: {expected_slug}.1).'
                    )
                })
            name_idx = m_name.group(1)

        if code_idx is not None and name_idx is not None and code_idx != name_idx:
            raise ValidationError({
                'class_name': (
                    f'Chỉ số hậu tố của tên lớp ({expected_slug}.{name_idx}) '
                    f'phải khớp với mã lớp ({self.subject.subject_code}.{code_idx}).'
                )
            })

    def __str__(self):
        return f'{self.class_code} - {self.class_name}'


class Student(models.Model):
    GENDERS = [('Nam', 'Nam'), ('Nữ', 'Nữ'), ('Khác', 'Khác')]

    student_code = models.CharField('Mã SV', max_length=20, unique=True)
    full_name = models.CharField('Họ tên', max_length=100)
    birth_date = models.DateField('Ngày sinh', null=True, blank=True)
    gender = models.CharField('Giới tính', max_length=5, choices=GENDERS, default='Nam')
    email = models.EmailField('Email', blank=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        verbose_name='Khoa',
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name='Tài khoản đăng nhập',
    )

    class Meta:
        db_table = 'students'
        verbose_name = 'Sinh viên'
        verbose_name_plural = 'Sinh viên'
        ordering = ['student_code']

    def clean(self):
        super().clean()
        if self.student_code:
            self.student_code = self.student_code.strip().upper()
            if not re.match(r'^A\d{5}$', self.student_code):
                raise ValidationError({
                    'student_code': (
                        'Mã sinh viên phải gồm 6 ký tự: bắt đầu bằng chữ A in hoa và 5 chữ số '
                        '(ví dụ: A48140).'
                    )
                })
        if self.user_id and not self.user.is_student_role:
            raise ValidationError({
                'user': 'Chỉ được gắn tài khoản có vai trò Sinh viên.'
            })
        if self.pk:
            old = Student.objects.filter(pk=self.pk).values('department_id').first()
            if old and old['department_id'] != self.department_id and self.score_set.exists():
                raise ValidationError({
                    'department': 'Không thể đổi khoa khi sinh viên đã có lớp học phần / điểm thi.'
                })

    def __str__(self):
        return f'{self.student_code} - {self.full_name}'
