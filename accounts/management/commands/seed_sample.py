from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from accounts.models import User
from catalog.models import ClassRoom, Department, Student, Subject
from scores.models import Score


class Command(BaseCommand):
    help = 'Tạo dữ liệu mẫu (Khoa, Môn học, Lớp học phần, Sinh viên, Điểm) để kiểm thử nhanh.'

    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Quản trị viên',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()

        d_cntt, _ = Department.objects.get_or_create(
            dept_code='CNTT', defaults={'dept_name': 'Công nghệ thông tin'}
        )
        d_kt, _ = Department.objects.get_or_create(
            dept_code='KT', defaults={'dept_name': 'Kinh tế'}
        )

        s_web, _ = Subject.objects.get_or_create(
            subject_code='IT333',
            defaults={'subject_name': 'Công nghệ Web', 'credits': 3, 'department': d_cntt},
        )
        s_db, _ = Subject.objects.get_or_create(
            subject_code='IT201',
            defaults={'subject_name': 'Cơ sở dữ liệu', 'credits': 3, 'department': d_cntt},
        )
        s_econ, _ = Subject.objects.get_or_create(
            subject_code='EC101',
            defaults={'subject_name': 'Kinh tế vi mô', 'credits': 2, 'department': d_kt},
        )

        c_web1, _ = ClassRoom.objects.get_or_create(
            class_code='IT333.1',
            defaults={'class_name': 'congngheweb.1', 'subject': s_web},
        )
        c_web2, _ = ClassRoom.objects.get_or_create(
            class_code='IT333.2',
            defaults={'class_name': 'congngheweb.2', 'subject': s_web},
        )
        c_db1, _ = ClassRoom.objects.get_or_create(
            class_code='IT201.1',
            defaults={'class_name': 'cosodulieu.1', 'subject': s_db},
        )
        c_econ1, _ = ClassRoom.objects.get_or_create(
            class_code='EC101.1',
            defaults={'class_name': 'kinhtevimo.1', 'subject': s_econ},
        )

        sv_user, sv_created = User.objects.get_or_create(
            username='A48140',
            defaults={'first_name': 'Nguyễn Văn An', 'role': User.Role.STUDENT},
        )
        if sv_created:
            sv_user.set_password('sv123456')
            sv_user.save()

        samples = [
            ('A48140', 'Nguyễn Văn An', date(2004, 1, 15), 'Nam', 'an@example.com', d_cntt, sv_user),
            ('A48141', 'Trần Thị Bình', date(2004, 3, 20), 'Nữ', 'binh@example.com', d_cntt, None),
            ('A48142', 'Lê Minh Cường', date(2004, 7, 10), 'Nam', 'cuong@example.com', d_cntt, None),
            ('A48143', 'Phạm Thu Dung', date(2004, 11, 5), 'Nữ', 'dung@example.com', d_kt, None),
            ('A48144', 'Hoàng Quốc Bảo', date(2004, 5, 18), 'Nam', 'bao@example.com', d_kt, None),
        ]
        students = []
        for code, name, dob, gender, email, dept, usr in samples:
            st, _ = Student.objects.get_or_create(
                student_code=code,
                defaults={
                    'full_name': name,
                    'birth_date': dob,
                    'gender': gender,
                    'email': email,
                    'department': dept,
                    'user': usr,
                },
            )
            students.append(st)

        score_pairs = [
            (students[0], c_web1, Decimal('8.5'), Decimal('9.0')),
            (students[0], c_db1, Decimal('7.0'), Decimal('7.5')),
            (students[1], c_web1, Decimal('6.5'), Decimal('7.0')),
            (students[2], c_web2, Decimal('3.0'), Decimal('3.5')),
            (students[3], c_econ1, Decimal('8.0'), Decimal('8.5')),
        ]
        for st, cls, p, e in score_pairs:
            Score.objects.get_or_create(
                student=st,
                classroom=cls,
                defaults={'process_score': p, 'exam_score': e},
            )

        self.stdout.write(self.style.SUCCESS(
            'Đã tạo dữ liệu mẫu! Tài khoản: admin/admin123 (Admin), A48140/sv123456 (Sinh viên).'
        ))
