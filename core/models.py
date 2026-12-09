
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):

    ROLE_CHOICES = [
        ("ADMIN", "Quản trị viên"),
        ("LECTURER", "Giảng viên"),
        ("STUDENT", "Sinh viên"),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="STUDENT",
        verbose_name="Vai trò"
    )

    phone = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        verbose_name="Số điện thoại"
    )

    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"



class Student(models.Model):
    GENDER_CHOICES = [
        ("MALE", "Nam"),
        ("FEMALE", "Nữ"),
        ("OTHER", "Khác"),
    ]

    user = models.OneToOneField(
        "core.User",
        on_delete=models.CASCADE,
        related_name="student_profile",
        verbose_name="Tài khoản"
    )
    student_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Mã sinh viên"
    )
    date_of_birth = models.DateField(
        null=True,
        blank=True,
        verbose_name="Ngày sinh"
    )
    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES,
        blank=True,
        verbose_name="Giới tính"
    )
    address = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Địa chỉ"
    )
    class_name = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Lớp hành chính"
    )
    enrollment_year = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Năm nhập học"
    )

    def __str__(self):
        return f"{self.student_code} - {self.user.get_full_name()}"


class Lecturer(models.Model):
    user = models.OneToOneField(
        "core.User",
        on_delete=models.CASCADE,
        related_name="lecturer_profile",
        verbose_name="Tài khoản"
    )
    lecturer_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Mã giảng viên"
    )
    department = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Khoa/Bộ môn"
    )
    academic_title = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Học hàm/Học vị"
    )

    def __str__(self):
        return f"{self.lecturer_code} - {self.user.get_full_name()}"


class Course(models.Model):
    course_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Mã môn học"
    )
    course_name = models.CharField(
        max_length=150,
        verbose_name="Tên môn học"
    )
    credits = models.PositiveSmallIntegerField(
        default=3,
        verbose_name="Số tín chỉ"
    )
    description = models.TextField(
        blank=True,
        verbose_name="Mô tả"
    )

    def __str__(self):
        return f"{self.course_code} - {self.course_name}"


class Semester(models.Model):
    semester_name = models.CharField(
        max_length=50,
        verbose_name="Tên học kỳ"
    )
    academic_year = models.CharField(
        max_length=20,
        verbose_name="Năm học"
    )
    start_date = models.DateField(
        verbose_name="Ngày bắt đầu"
    )
    end_date = models.DateField(
        verbose_name="Ngày kết thúc"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["semester_name", "academic_year"],
                name="unique_semester_year"
            )
        ]

    def __str__(self):
        return f"{self.semester_name} - {self.academic_year}"


class CourseSection(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="sections",
        verbose_name="Môn học"
    )
    semester = models.ForeignKey(
        Semester,
        on_delete=models.PROTECT,
        related_name="sections",
        verbose_name="Học kỳ"
    )
    lecturer = models.ForeignKey(
        Lecturer,
        on_delete=models.PROTECT,
        related_name="sections",
        verbose_name="Giảng viên"
    )
    section_code = models.CharField(
        max_length=30,
        unique=True,
        verbose_name="Mã lớp học phần"
    )
    capacity = models.PositiveIntegerField(
        default=50,
        verbose_name="Sĩ số tối đa"
    )
    room = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Phòng học"
    )

    def __str__(self):
        return f"{self.section_code} - {self.course.course_name}"



class Enrollment(models.Model):

    STATUS_CHOICES = [
        ("ENROLLED", "Đang học"),
        ("DROPPED", "Đã hủy"),
        ("COMPLETED", "Đã hoàn thành"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="enrollments",
        verbose_name="Sinh viên"
    )

    section = models.ForeignKey(
        CourseSection,
        on_delete=models.PROTECT,
        related_name="enrollments",
        verbose_name="Lớp học phần"
    )

    enrolled_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Ngày đăng ký"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="ENROLLED",
        verbose_name="Trạng thái"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "section"],
                name="unique_student_section"
            )
        ]

    def __str__(self):
        return f"{self.student.student_code} - {self.section.section_code}"




class GradingRule(models.Model):

    section = models.OneToOneField(
        CourseSection,
        on_delete=models.CASCADE,
        related_name="grading_rule",
        verbose_name="Lớp học phần"
    )

    process_weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=30,
        verbose_name="Tỷ trọng quá trình (%)"
    )

    exam_weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=70,
        verbose_name="Tỷ trọng thi (%)"
    )

    def __str__(self):
        return f"{self.section.section_code} - Quy định điểm"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.process_weight < 0 or self.exam_weight < 0:
            raise ValidationError("Tỷ trọng điểm không được âm.")

        if self.process_weight + self.exam_weight != 100:
            raise ValidationError(
                "Tổng tỷ trọng điểm phải bằng 100%."
            )




class GradeScale(models.Model):

    letter_grade = models.CharField(
        max_length=5,
        verbose_name="Điểm chữ"
    )

    min_score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        verbose_name="Điểm tối thiểu"
    )

    max_score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        verbose_name="Điểm tối đa"
    )

    grade_point = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        verbose_name="Điểm hệ 4"
    )

    is_pass = models.BooleanField(
        default=False,
        verbose_name="Đạt"
    )

    def __str__(self):
        return f"{self.letter_grade} ({self.min_score}-{self.max_score})"

    class Meta:
        ordering = ["min_score"]



class Gradebook(models.Model):

    STATUS_CHOICES = [
        ("DRAFT", "Bản nháp"),
        ("SUBMITTED", "Đã gửi duyệt"),
        ("APPROVED", "Đã duyệt"),
        ("LOCKED", "Đã khóa"),
    ]

    section = models.OneToOneField(
        CourseSection,
        on_delete=models.PROTECT,
        related_name="gradebook",
        verbose_name="Lớp học phần"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="DRAFT",
        verbose_name="Trạng thái"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"Bảng điểm {self.section.section_code}"



class Grade(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="grades",
        verbose_name="Sinh viên"
    )

    section = models.ForeignKey(
        CourseSection,
        on_delete=models.PROTECT,
        related_name="grades",
        verbose_name="Lớp học phần"
    )

    process_score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Điểm quá trình"
    )

    exam_score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Điểm thi"
    )

    total_score = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Điểm tổng kết"
    )

    letter_grade = models.CharField(
        max_length=5,
        null=True,
        blank=True,
        verbose_name="Điểm chữ"
    )

    grade_point = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Điểm hệ 4"
    )

    is_pass = models.BooleanField(
        null=True,
        blank=True,
        verbose_name="Đạt môn"
    )

    is_published = models.BooleanField(
        default=False,
        verbose_name="Đã công bố"
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "section"],
                name="unique_student_grade_section"
            )
        ]

    def __str__(self):
        return f"{self.student.student_code} - {self.section.section_code}"




class GradeHistory(models.Model):

    grade = models.ForeignKey(
        Grade,
        on_delete=models.PROTECT,
        related_name="histories",
        verbose_name="Bản ghi điểm"
    )

    changed_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Người thay đổi"
    )

    old_data = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Dữ liệu cũ"
    )

    new_data = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Dữ liệu mới"
    )

    reason = models.TextField(
        blank=True,
        verbose_name="Lý do thay đổi"
    )

    changed_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Thời gian thay đổi"
    )

    def __str__(self):
        return f"Lịch sử điểm #{self.grade_id}"




class AuditLog(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Người thực hiện"
    )

    action = models.CharField(
        max_length=100,
        verbose_name="Hành động"
    )

    model_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Tên model"
    )

    object_id = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="ID đối tượng"
    )

    description = models.TextField(
        blank=True,
        verbose_name="Mô tả"
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="Địa chỉ IP"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Thời gian"
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.created_at}"



