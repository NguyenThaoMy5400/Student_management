# Generated manually to match LecturerProfile and Subject.lecturer

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("academics", "0002_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LecturerProfile",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "lecturer_code",
                    models.CharField(
                        max_length=30,
                        unique=True,
                        verbose_name="Mã giảng viên",
                    ),
                ),
                (
                    "full_name",
                    models.CharField(max_length=150, verbose_name="Họ và tên"),
                ),
                (
                    "email",
                    models.EmailField(blank=True, max_length=254, verbose_name="Email"),
                ),
                (
                    "phone",
                    models.CharField(
                        blank=True,
                        max_length=20,
                        verbose_name="Số điện thoại",
                    ),
                ),
                (
                    "is_active",
                    models.BooleanField(
                        default=True,
                        verbose_name="Đang công tác / Hoạt động",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "department",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="lecturers",
                        to="academics.major",
                        verbose_name="Bộ môn / Khoa",
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="lecturer_profile",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="Tài khoản đăng nhập",
                    ),
                ),
            ],
            options={
                "verbose_name": "Hồ sơ giảng viên",
                "verbose_name_plural": "Danh sách giảng viên",
                "db_table": "academics_lecturer_profile",
                "ordering": ["lecturer_code"],
            },
        ),
        migrations.AddField(
            model_name="subject",
            name="lecturer",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="assigned_subjects",
                to="academics.lecturerprofile",
                verbose_name="Giảng viên phụ trách",
            ),
        ),
    ]
