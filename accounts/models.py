from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model supporting Admin and Student roles."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        STUDENT = 'student', 'Sinh viên'

    role = models.CharField(
        'Vai trò',
        max_length=10,
        choices=Role.choices,
        default=Role.STUDENT,
    )

    @property
    def is_admin_role(self) -> bool:
        return self.is_superuser or self.role == self.Role.ADMIN

    @property
    def is_student_role(self) -> bool:
        return self.role == self.Role.STUDENT and not self.is_superuser
