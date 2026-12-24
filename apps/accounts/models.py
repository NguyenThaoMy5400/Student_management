from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user supporting ADMIN and STUDENT roles with active/locked control."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Quản trị viên"
        LECTURER = "LECTURER", "Giảng viên"
        STUDENT = "STUDENT", "Sinh viên"

    full_name = models.CharField(max_length=150, blank=True, verbose_name="Họ và tên")
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        verbose_name="Vai trò",
    )

    class Meta:
        db_table = "accounts_user"
        ordering = ["-date_joined"]
        verbose_name = "Tài khoản"
        verbose_name_plural = "Danh sách tài khoản"

    @property
    def display_name(self) -> str:
        return self.full_name or self.get_full_name() or self.username

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_lecturer_role(self) -> bool:
        return self.role == self.Role.LECTURER

    @property
    def is_student_role(self) -> bool:
        return self.role == self.Role.STUDENT

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.username} ({self.get_role_display()})"
