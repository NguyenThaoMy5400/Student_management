from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.academics.models import Enrollment


def default_grade_scale():
    return [
        {"min_score": 8.4, "letter": "A", "gpa_4": 4.0},
        {"min_score": 7.5, "letter": "B+", "gpa_4": 3.5},
        {"min_score": 6.5, "letter": "B", "gpa_4": 3.0},
        {"min_score": 6.0, "letter": "C+", "gpa_4": 2.5},
        {"min_score": 5.5, "letter": "C", "gpa_4": 2.0},
        {"min_score": 5.0, "letter": "D+", "gpa_4": 1.5},
        {"min_score": 4.0, "letter": "D", "gpa_4": 1.0},
        {"min_score": 0.0, "letter": "F", "gpa_4": 0.0},
    ]


class GradeRule(models.Model):
    """Cấu hình quy tắc tính điểm (mặc định 30% quá trình + 70% thi, qua môn >= 4.0)."""

    name = models.CharField(max_length=100, default="Quy tắc mặc định", verbose_name="Tên quy tắc")
    process_weight = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.30"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("1.00"))],
        verbose_name="Trọng số điểm quá trình",
    )
    exam_weight = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.70"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("1.00"))],
        verbose_name="Trọng số điểm thi",
    )
    rounding_decimals = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(0), MaxValueValidator(2)],
        verbose_name="Số chữ số thập phân làm tròn",
    )
    pass_threshold = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("4.00"),
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("10.00"))],
        verbose_name="Ngưỡng điểm qua môn",
    )
    grade_scale = models.JSONField(default=default_grade_scale, verbose_name="Bảng quy đổi điểm chữ / hệ 4")
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "grading_rule"
        verbose_name = "Quy tắc tính điểm"
        verbose_name_plural = "Quy tắc tính điểm"

    @classmethod
    def get_active(cls) -> "GradeRule":
        rule = cls.objects.filter(is_active=True).order_by("-id").first()
        if not rule:
            rule = cls.objects.create()
        return rule

    def __str__(self) -> str:
        p_pct = int(self.process_weight * 100)
        e_pct = int(self.exam_weight * 100)
        return f"{self.name} ({p_pct}% + {e_pct}%)"


class Grade(models.Model):
    """Bảng điểm của từng sinh viên theo môn học."""

    enrollment = models.OneToOneField(
        Enrollment,
        on_delete=models.CASCADE,
        related_name="grade",
        verbose_name="Đăng ký môn học",
    )
    process_score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("10.00"))],
        verbose_name="Điểm quá trình",
    )
    exam_score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("10.00"))],
        verbose_name="Điểm thi",
    )
    final_score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Điểm tổng kết",
    )
    letter_grade = models.CharField(max_length=5, blank=True, verbose_name="Điểm chữ")
    gpa_4 = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Điểm hệ 4",
    )
    is_passed = models.BooleanField(null=True, blank=True, verbose_name="Đạt/Trượt")
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_grades",
    )

    class Meta:
        db_table = "grading_grade"
        ordering = ["enrollment__student__student_code"]
        verbose_name = "Điểm môn học"
        verbose_name_plural = "Bảng điểm"

    def __str__(self) -> str:
        return f"{self.enrollment.student.student_code} - {self.enrollment.subject.code}: {self.final_score}"
