# Generated manually to match updated accounts.User.Role

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="role",
            field=models.CharField(
                choices=[
                    ("ADMIN", "Quản trị viên"),
                    ("LECTURER", "Giảng viên"),
                    ("STUDENT", "Sinh viên"),
                ],
                default="STUDENT",
                max_length=20,
                verbose_name="Vai trò",
            ),
        ),
    ]
