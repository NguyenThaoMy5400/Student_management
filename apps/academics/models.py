from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Major(models.Model):
    """Ngành học."""

    code = models.CharField(max_length=20, unique=True, verbose_name="Mã ngành")
    name = models.CharField(max_length=150, verbose_name="Tên ngành")
    description = models.TextField(blank=True, verbose_name="Mô tả")
    is_active = models.BooleanField(default=True, verbose_name="Đang hoạt động")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "academics_major"
        ordering = ["code"]
        verbose_name = "Ngành học"
        verbose_name_plural = "Danh sách ngành học"

    def __str__(self) -> str:
        return f"[{self.code}] {self.name}"


class StudentProfile(models.Model):
    """Hồ sơ sinh viên."""

    class Gender(models.TextChoices):
        MALE = "Nam", "Nam"
        FEMALE = "Nữ", "Nữ"
        OTHER = "Khác", "Khác"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="student_profile",
        verbose_name="Tài khoản đăng nhập",
    )
    student_code = models.CharField(max_length=30, unique=True, verbose_name="Mã sinh viên")
    full_name = models.CharField(max_length=150, verbose_name="Họ và tên")
    date_of_birth = models.DateField(null=True, blank=True, verbose_name="Ngày sinh")
    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        default=Gender.MALE,
        verbose_name="Giới tính",
    )
    email = models.EmailField(blank=True, verbose_name="Email")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Số điện thoại")
    major = models.ForeignKey(
        Major,
        on_delete=models.PROTECT,
        related_name="students",
        verbose_name="Ngành học",
    )
    is_active = models.BooleanField(default=True, verbose_name="Đang học / Hoạt động")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "academics_student_profile"
        ordering = ["student_code"]
        verbose_name = "Hồ sơ sinh viên"
        verbose_name_plural = "Danh sách sinh viên"

    def __str__(self) -> str:
        return f"{self.student_code} - {self.full_name}"


class LecturerProfile(models.Model):
    """Hồ sơ giảng viên."""

    class Degree(models.TextChoices):
        BACHELOR = "Cử nhân", "Cử nhân / Kỹ sư"
        MASTER = "Thạc sĩ", "Thạc sĩ"
        DOCTOR = "Tiến sĩ", "Tiến sĩ"
        ASSOC_PROF = "Phó Giáo sư", "Phó Giáo sư"
        PROFESSOR = "Giáo sư", "Giáo sư"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lecturer_profile",
        verbose_name="Tài khoản đăng nhập",
    )
    lecturer_code = models.CharField(max_length=30, unique=True, verbose_name="Mã giảng viên")
    full_name = models.CharField(max_length=150, verbose_name="Họ và tên")
    degree = models.CharField(
        max_length=30,
        choices=Degree.choices,
        default=Degree.MASTER,
        verbose_name="Học vị",
    )
    department = models.ForeignKey(
        Major,
        on_delete=models.PROTECT,
        related_name="lecturers",
        verbose_name="Bộ môn / Khoa",
    )
    email = models.EmailField(blank=True, verbose_name="Email")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Số điện thoại")
    is_active = models.BooleanField(default=True, verbose_name="Đang công tác / Hoạt động")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "academics_lecturer_profile"
        ordering = ["lecturer_code"]
        verbose_name = "Hồ sơ giảng viên"
        verbose_name_plural = "Danh sách giảng viên"

    def __str__(self) -> str:
        return f"{self.lecturer_code} - {self.full_name}"


class Subject(models.Model):
    """Môn học do Admin quản lý và phân công Giảng viên phụ trách."""

    code = models.CharField(max_length=20, unique=True, verbose_name="Mã môn")
    name = models.CharField(max_length=150, verbose_name="Tên môn")
    credits = models.PositiveSmallIntegerField(
        default=3,
        validators=[MinValueValidator(1)],
        verbose_name="Số tín chỉ",
    )
    description = models.TextField(blank=True, verbose_name="Mô tả")
    major = models.ForeignKey(
        Major,
        on_delete=models.PROTECT,
        related_name="subjects",
        verbose_name="Ngành học",
    )
    lecturer = models.ForeignKey(
        LecturerProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_subjects",
        verbose_name="Giảng viên phụ trách",
    )
    is_grade_locked = models.BooleanField(default=False, verbose_name="Khóa bảng điểm")
    locked_at = models.DateTimeField(null=True, blank=True)
    locked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="locked_subjects",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "academics_subject"
        ordering = ["code"]
        verbose_name = "Môn học"
        verbose_name_plural = "Danh sách môn học"

    def __str__(self) -> str:
        return f"[{self.code}] {self.name}"


class Enrollment(models.Model):
    """Danh sách sinh viên tham gia môn học."""

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="Môn học",
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="enrollments",
        verbose_name="Sinh viên",
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "academics_enrollment"
        unique_together = ("subject", "student")
        ordering = ["student__student_code"]
        verbose_name = "Đăng ký môn học"
        verbose_name_plural = "Danh sách học viên theo môn"

    def __str__(self) -> str:
        return f"{self.student.student_code} -> {self.subject.code}"
