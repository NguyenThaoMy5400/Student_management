from datetime import date
from decimal import Decimal
from django.test import TestCase
from rest_framework.test import APIClient

from apps.academics.models import Enrollment, LecturerProfile, Major, StudentProfile, Subject
from apps.accounts.models import User
from apps.grading.models import GradeRule


class GradePortalAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.rule = GradeRule.get_active()

        self.admin = User.objects.create_user(
            username="admin_test",
            password="Password123",
            full_name="Admin Test",
            role=User.Role.ADMIN,
            is_staff=True,
        )
        self.major = Major.objects.create(code="CNTT", name="Công nghệ thông tin")

        self.lecturer_user = User.objects.create_user(
            username="GV001",
            password="Password123",
            full_name="TS. Trần Minh Tuấn",
            role=User.Role.LECTURER,
        )
        self.lecturer = LecturerProfile.objects.create(
            user=self.lecturer_user,
            lecturer_code="GV001",
            full_name="Trần Minh Tuấn",
            degree=LecturerProfile.Degree.DOCTOR,
            department=self.major,
            email="tuan@gradeportal.edu.vn",
            phone="0901234501",
        )

        self.subj1 = Subject.objects.create(
            code="CS101", name="Lập trình Cơ bản", credits=3, major=self.major, lecturer=self.lecturer
        )
        self.subj2 = Subject.objects.create(code="INT301", name="Mạng máy tính", credits=3, major=self.major)

        self.student_user = User.objects.create_user(
            username="SV240105",
            password="Password123",
            full_name="Nguyễn Văn An",
            role=User.Role.STUDENT,
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            student_code="SV240105",
            full_name="Nguyễn Văn An",
            date_of_birth=date(2003, 4, 12),
            gender="Nam",
            email="an@student.edu.vn",
            phone="0987654321",
            major=self.major,
        )

    def test_locked_account_cannot_login(self):
        self.student_user.is_active = False
        self.student_user.save()
        res = self.client.post(
            "/api/v1/accounts/login/",
            {"username": "SV240105", "password": "Password123"},
            format="json",
        )
        self.assertEqual(res.status_code, 400)

    def test_grade_calculation_and_lock_workflow(self):
        self.client.force_authenticate(user=self.admin)
        add_res = self.client.post(
            f"/api/v1/academics/subjects/{self.subj1.id}/roster/add/",
            {"student_ids": [self.student.id]},
            format="json",
        )
        self.assertEqual(add_res.status_code, 200)
        enr = Enrollment.objects.get(subject=self.subj1, student=self.student)

        save_res = self.client.post(
            f"/api/v1/grading/subjects/{self.subj1.id}/scores/",
            {"scores": [{"enrollment_id": enr.id, "process_score": 8.5, "exam_score": 7.0}]},
            format="json",
        )
        self.assertEqual(save_res.status_code, 200)

        enr.refresh_from_db()
        self.assertEqual(enr.grade.final_score, Decimal("7.50"))
        self.assertEqual(enr.grade.letter_grade, "B+")
        self.assertTrue(enr.grade.is_passed)

        # Lock gradebook and verify updates are rejected
        lock_res = self.client.post(f"/api/v1/grading/subjects/{self.subj1.id}/toggle-lock/")
        self.assertEqual(lock_res.status_code, 200)
        self.assertTrue(lock_res.data["is_grade_locked"])

        blocked_res = self.client.post(
            f"/api/v1/grading/subjects/{self.subj1.id}/scores/",
            {"scores": [{"enrollment_id": enr.id, "process_score": 9.0, "exam_score": 9.0}]},
            format="json",
        )
        self.assertEqual(blocked_res.status_code, 400)

    def test_delete_student_with_enrollment_archives_instead(self):
        Enrollment.objects.create(subject=self.subj1, student=self.student)
        self.client.force_authenticate(user=self.admin)
        res = self.client.delete(f"/api/v1/academics/students/{self.student.id}/")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["archived"])
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_active)

    def test_student_curriculum_results_and_export(self):
        enr = Enrollment.objects.create(subject=self.subj1, student=self.student)
        self.client.force_authenticate(user=self.admin)
        self.client.post(
            f"/api/v1/grading/subjects/{self.subj1.id}/scores/",
            {"scores": [{"enrollment_id": enr.id, "process_score": 4.0, "exam_score": 2.5}]},
            format="json",
        )

        # Export Excel & PDF as admin
        excel_res = self.client.get(f"/api/v1/reports/export/excel/?subject_id={self.subj1.id}")
        self.assertEqual(excel_res.status_code, 200)
        pdf_res = self.client.get(f"/api/v1/reports/export/pdf/?subject_id={self.subj1.id}")
        self.assertEqual(pdf_res.status_code, 200)

        # Student sees both CS101 (graded) and INT301 (ungraded/blank)
        self.client.force_authenticate(user=self.student_user)
        cur_res = self.client.get("/api/v1/academics/me/curriculum-results/")
        self.assertEqual(cur_res.status_code, 200)
        self.assertEqual(cur_res.data["total_subjects"], 2)
        self.assertEqual(cur_res.data["graded_count"], 1)
        self.assertEqual(cur_res.data["ungraded_count"], 1)

    def test_lecturer_assigned_subjects_grading_stats_and_archive(self):
        enr = Enrollment.objects.create(subject=self.subj1, student=self.student)
        self.client.force_authenticate(user=self.lecturer_user)

        # Lecturer only sees CS101 (assigned), not INT301
        subj_res = self.client.get("/api/v1/academics/lecturer/me/subjects/")
        self.assertEqual(subj_res.status_code, 200)
        self.assertEqual(len(subj_res.data), 1)
        self.assertEqual(subj_res.data[0]["code"], "CS101")

        # Lecturer can grade assigned subject CS101
        grade_res = self.client.post(
            f"/api/v1/grading/subjects/{self.subj1.id}/scores/",
            {"scores": [{"enrollment_id": enr.id, "process_score": 8.5, "exam_score": 7.0}]},
            format="json",
        )
        self.assertEqual(grade_res.status_code, 200)

        # Lecturer CANNOT grade unassigned subject INT301
        forbidden_res = self.client.get(f"/api/v1/grading/subjects/{self.subj2.id}/scores/")
        self.assertEqual(forbidden_res.status_code, 403)

        # Lecturer views stats & exports Excel/PDF for CS101
        stats_res = self.client.get(f"/api/v1/reports/lecturer/subjects/{self.subj1.id}/stats/")
        self.assertEqual(stats_res.status_code, 200)
        self.assertEqual(stats_res.data["summary"]["passed_count"], 1)

        roster_pdf = self.client.get(f"/api/v1/reports/lecturer/subjects/{self.subj1.id}/export/pdf/?mode=roster")
        self.assertEqual(roster_pdf.status_code, 200)

        # Admin deleting lecturer with assigned subjects archives instead
        self.client.force_authenticate(user=self.admin)
        del_res = self.client.delete(f"/api/v1/academics/lecturers/{self.lecturer.id}/")
        self.assertEqual(del_res.status_code, 200)
        self.assertTrue(del_res.data["archived"])
        self.lecturer.refresh_from_db()
        self.assertFalse(self.lecturer.is_active)

    def test_subject_lecturer_filter_and_account_deletion_logic(self):
        self.client.force_authenticate(user=self.admin)

        # Filter subjects by assigned lecturer vs unassigned
        assigned_res = self.client.get(f"/api/v1/academics/subjects/?lecturer_id={self.lecturer.id}")
        self.assertEqual(assigned_res.status_code, 200)
        self.assertEqual(len(assigned_res.data), 1)
        self.assertEqual(assigned_res.data[0]["code"], "CS101")

        unassigned_res = self.client.get("/api/v1/academics/subjects/?lecturer_id=unassigned")
        self.assertEqual(unassigned_res.status_code, 200)
        self.assertEqual(len(unassigned_res.data), 1)
        self.assertEqual(unassigned_res.data[0]["code"], "INT301")

        # Cannot delete currently logged-in account
        self_del = self.client.delete(f"/api/v1/accounts/{self.admin.id}/")
        self.assertEqual(self_del.status_code, 400)

        # Account linked to student with NO enrollments -> hard deletes User, preserves StudentProfile
        stu_del = self.client.delete(f"/api/v1/accounts/{self.student_user.id}/")
        self.assertEqual(stu_del.status_code, 200)
        self.assertFalse(stu_del.data["archived"])
        self.student.refresh_from_db()
        self.assertIsNone(self.student.user)

        # Account linked to lecturer WITH assigned subject -> locks/archives User instead of deleting
        lec_del = self.client.delete(f"/api/v1/accounts/{self.lecturer_user.id}/")
        self.assertEqual(lec_del.status_code, 200)
        self.assertTrue(lec_del.data["archived"])
        self.lecturer_user.refresh_from_db()
        self.assertFalse(self.lecturer_user.is_active)
