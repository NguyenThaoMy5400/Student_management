from datetime import date
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.academics.models import Enrollment, LecturerProfile, Major, StudentProfile, Subject
from apps.accounts.models import User
from apps.grading.models import Grade, GradeRule
from apps.grading.services import apply_rule_to_grade


class Command(BaseCommand):
    help = "Tạo dữ liệu mẫu chuẩn cho GradePortal (Admin, Giảng viên, Sinh viên, Ngành học, Môn học, Bảng điểm)"

    @transaction.atomic
    def handle(self, *args, **options):
        rule = GradeRule.get_active()

        # 1. Admin account
        admin_user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "full_name": "ThangLong University",
                "email": "admin@gradeportal.edu.vn",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )
        if created:
            admin_user.set_password("Admin@123")
            admin_user.save()

        # 2. Majors
        major_cntt, _ = Major.objects.get_or_create(
            code="CNTT",
            defaults={
                "name": "Công nghệ thông tin",
                "description": "Đào tạo kỹ sư phần mềm, hệ thống thông tin và trí tuệ nhân tạo.",
            },
        )
        major_kt, _ = Major.objects.get_or_create(
            code="KT",
            defaults={
                "name": "Kinh tế số",
                "description": "Đào tạo phân tích dữ liệu kinh doanh và thương mại điện tử.",
            },
        )

        # 2.5. Lecturers + Accounts
        lecturers_data = [
            ("GV001", "Trần Minh Tuấn", LecturerProfile.Degree.DOCTOR, major_cntt, "tuan.tm@gradeportal.edu.vn", "0901234501"),
            ("GV002", "Lê Thị Lan", LecturerProfile.Degree.MASTER, major_cntt, "lan.lt@gradeportal.edu.vn", "0901234502"),
            ("GV003", "Phạm Quốc Việt", LecturerProfile.Degree.DOCTOR, major_kt, "viet.pq@gradeportal.edu.vn", "0901234503"),
        ]
        lecturers_map = {}
        for l_code, l_name, l_degree, dept, l_email, l_phone in lecturers_data:
            l_user, lu_created = User.objects.get_or_create(
                username=l_code,
                defaults={
                    "full_name": l_name,
                    "email": l_email,
                    "role": User.Role.LECTURER,
                    "is_active": True,
                },
            )
            if lu_created:
                l_user.set_password("gv@123")
                l_user.save()

            l_profile, _ = LecturerProfile.objects.get_or_create(
                lecturer_code=l_code,
                defaults={
                    "user": l_user,
                    "full_name": l_name,
                    "degree": l_degree,
                    "department": dept,
                    "email": l_email,
                    "phone": l_phone,
                    "is_active": True,
                },
            )
            lecturers_map[l_code] = l_profile

        # 3. Subjects (CNTT curriculum + KT, assigned to lecturers)
        cntt_subjects_data = [
            ("CS101", "Lập trình Cơ bản", 3, "Nhập môn tư duy lập trình với Python.", "GV001"),
            ("INT101", "Nhập môn Công nghệ thông tin", 3, "Tổng quan ngành CNTT.", "GV001"),
            ("INT102", "Lập trình cơ sở", 4, "Kỹ thuật lập trình cấu trúc và hàm.", "GV001"),
            ("MAT101", "Toán cao cấp A1", 3, "Giải tích và đại số tuyến tính.", "GV002"),
            ("INT201", "Cấu trúc dữ liệu và giải thuật", 4, "Danh sách, cây, đồ thị và thuật toán.", "GV002"),
            ("INT202", "Cơ sở dữ liệu", 3, "Thiết kế CSDL quan hệ và SQL.", "GV001"),
            ("INT301", "Mạng máy tính", 3, "Kiến trúc TCP/IP và giao thức mạng.", "GV002"),
            ("INT302", "Hệ điều hành", 3, "Quản lý tiến trình, bộ nhớ và file system.", "GV002"),
            ("INT305", "Phát triển ứng dụng Web", 4, "Xây dựng ứng dụng Web với Django và REST API.", "GV001"),
            ("INT401", "Trí tuệ nhân tạo", 3, "Tìm kiếm heuristic và học máy cơ bản.", "GV002"),
        ]
        subjects_map = {}
        for code, name, credits, desc, lec_code in cntt_subjects_data:
            subj, _ = Subject.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "credits": credits,
                    "description": desc,
                    "major": major_cntt,
                    "lecturer": lecturers_map[lec_code],
                },
            )
            if not subj.lecturer:
                subj.lecturer = lecturers_map[lec_code]
                subj.save(update_fields=["lecturer"])
            subjects_map[code] = subj

        Subject.objects.get_or_create(
            code="ECO101",
            defaults={
                "name": "Kinh tế học đại cương",
                "credits": 3,
                "description": "Nguyên lý kinh tế vi mô và vĩ mô.",
                "major": major_kt,
                "lecturer": lecturers_map["GV003"],
            },
        )

        # 4. Students + Accounts
        students_data = [
            ("SV240105", "Nguyễn Văn An", date(2003, 4, 12), "Nam", "an.nv240105@student.edu.vn", "0987654321", major_cntt),
            ("SV220101", "Nguyễn Văn Anh", date(2003, 1, 15), "Nam", "anh.nv220101@student.edu.vn", "0912345601", major_cntt),
            ("SV220102", "Trần Thị Bình", date(2003, 5, 20), "Nữ", "binh.tt220102@student.edu.vn", "0912345602", major_cntt),
            ("SV220103", "Lê Hoàng Cường", date(2003, 8, 9), "Nam", "cuong.lh220103@student.edu.vn", "0912345603", major_cntt),
            ("SV220104", "Phạm Minh Đức", date(2003, 11, 2), "Nam", "duc.pm220104@student.edu.vn", "0912345604", major_cntt),
            ("SV220105", "Đỗ Thùy Dương", date(2003, 3, 18), "Nữ", "duong.dt220105@student.edu.vn", "0912345605", major_cntt),
            ("SV220106", "Hoàng Minh Hải", date(2003, 7, 25), "Nam", "hai.hm220106@student.edu.vn", "0912345606", major_cntt),
            ("SV220107", "Vũ Thu Hương", date(2003, 9, 14), "Nữ", "huong.vt220107@student.edu.vn", "0912345607", major_cntt),
            ("SV240201", "Trần Quốc Bảo", date(2004, 2, 10), "Nam", "bao.tq240201@student.edu.vn", "0912345699", major_kt),
        ]
        students_map = {}
        for code, name, dob, gender, email, phone, major in students_data:
            user, u_created = User.objects.get_or_create(
                username=code,
                defaults={
                    "full_name": name,
                    "email": email,
                    "role": User.Role.STUDENT,
                    "is_active": True,
                },
            )
            if u_created:
                user.set_password("sv@123")
                user.save()

            profile, _ = StudentProfile.objects.get_or_create(
                student_code=code,
                defaults={
                    "user": user,
                    "full_name": name,
                    "date_of_birth": dob,
                    "gender": gender,
                    "email": email,
                    "phone": phone,
                    "major": major,
                    "is_active": True,
                },
            )
            students_map[code] = profile

        # 5. Enrollments & Grades for CS101 (matching Admin mockup)
        cs101_scores = [
            ("SV220101", Decimal("8.5"), Decimal("7.0")),
            ("SV220102", Decimal("6.0"), Decimal("3.5")),
            ("SV220103", Decimal("4.0"), Decimal("2.5")),
            ("SV220104", Decimal("9.0"), Decimal("8.5")),
            ("SV220105", Decimal("7.2"), Decimal("6.0")),
            ("SV220106", Decimal("3.0"), Decimal("1.5")),
            ("SV220107", Decimal("8.0"), Decimal("7.5")),
        ]
        for s_code, p_score, e_score in cs101_scores:
            enr, _ = Enrollment.objects.get_or_create(
                subject=subjects_map["CS101"],
                student=students_map[s_code],
            )
            grade, _ = Grade.objects.get_or_create(enrollment=enr)
            grade.process_score = p_score
            grade.exam_score = e_score
            grade.updated_by = admin_user
            apply_rule_to_grade(grade, rule)
            grade.save()

        # 6. Enrollments & Grades for SV240105 (matching Student Portal mockup)
        an_scores = [
            ("INT101", Decimal("8.5"), Decimal("7.5")),
            ("INT102", Decimal("7.0"), Decimal("6.5")),
            ("MAT101", Decimal("4.0"), Decimal("3.5")),
            ("INT201", Decimal("8.0"), Decimal("8.5")),
            ("INT202", Decimal("9.0"), Decimal("8.0")),
        ]
        for subj_code, p_score, e_score in an_scores:
            enr, _ = Enrollment.objects.get_or_create(
                subject=subjects_map[subj_code],
                student=students_map["SV240105"],
            )
            grade, _ = Grade.objects.get_or_create(enrollment=enr)
            grade.process_score = p_score
            grade.exam_score = e_score
            grade.updated_by = admin_user
            apply_rule_to_grade(grade, rule)
            grade.save()

        self.stdout.write(self.style.SUCCESS("Đã tạo dữ liệu mẫu thành công!"))
        self.stdout.write("  Admin    : admin / Admin@123")
        self.stdout.write("  Lecturer : GV001 / gv@123")
        self.stdout.write("  Student  : SV240105 / sv@123")
