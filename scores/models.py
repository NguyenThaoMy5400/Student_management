from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from catalog.models import ClassRoom, Student

score_validators = [MinValueValidator(0), MaxValueValidator(10)]


class Score(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        verbose_name='Sinh viên',
    )
    classroom = models.ForeignKey(
        ClassRoom,
        on_delete=models.PROTECT,
        verbose_name='Lớp học phần',
    )
    process_score = models.DecimalField(
        'Điểm quá trình',
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=score_validators,
    )
    exam_score = models.DecimalField(
        'Điểm thi',
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=score_validators,
    )

    class Meta:
        db_table = 'scores'
        verbose_name = 'Điểm thi'
        verbose_name_plural = 'Điểm thi'
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'classroom'],
                name='uq_student_classroom',
            )
        ]

    def clean(self):
        super().clean()
        if self.student_id and self.classroom_id:
            if self.student.department_id != self.classroom.subject.department_id:
                raise ValidationError(
                    'Sinh viên chỉ được phép học các môn thuộc khoa của mình.'
                )
            dup_in_subject = (
                Score.objects.filter(
                    student_id=self.student_id,
                    classroom__subject_id=self.classroom.subject_id,
                )
                .exclude(pk=self.pk)
                .exists()
            )
            if dup_in_subject:
                raise ValidationError(
                    f'Sinh viên {self.student.student_code} đã có tên trong một lớp học phần khác '
                    f'của học phần {self.classroom.subject.subject_code}.'
                )

    def __str__(self):
        return f'{self.student.student_code} - {self.classroom.class_code}'
