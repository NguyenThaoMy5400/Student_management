# Generated manually to add academic degree field to LecturerProfile

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("academics", "0003_lecturerprofile_subject_lecturer"),
    ]

    operations = [
        migrations.AddField(
            model_name="lecturerprofile",
            name="degree",
            field=models.CharField(
                choices=[
                    ("Cử nhân", "Cử nhân / Kỹ sư"),
                    ("Thạc sĩ", "Thạc sĩ"),
                    ("Tiến sĩ", "Tiến sĩ"),
                    ("Phó Giáo sư", "Phó Giáo sư"),
                    ("Giáo sư", "Giáo sư"),
                ],
                default="Thạc sĩ",
                max_length=30,
                verbose_name="Học vị",
            ),
        ),
    ]
