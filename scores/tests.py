from decimal import Decimal
from io import BytesIO
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from accounts.models import User
from catalog.models import ClassRoom, Department, Student, Subject
from scores.models import Score
from scores.services import final_score, grade, stats_by_subject


class QLDiemTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_test',
            password='password123',
            role=User.Role.ADMIN,
        )
        self.student_user = User.objects.create_user(
            username='sv_test',
            password='password123',
            role=User.Role.STUDENT,
        )
        self.dept_cntt = Department.objects.create(dept_code='CNTT', dept_name='Công nghệ thông tin')
        self.dept_kt = Department.objects.create(dept_code='KT', dept_name='Kinh tế')

        self.sub1 = Subject.objects.create(
            subject_code='IT333', subject_name='Công nghệ Web', credits=3, department=self.dept_cntt
        )
        self.sub_kt = Subject.objects.create(
            subject_code='EC101', subject_name='Kinh tế vi mô', credits=2, department=self.dept_kt
        )

        self.cls1 = ClassRoom.objects.create(
            class_code='IT333.1', class_name='congngheweb.1', subject=self.sub1
        )
        self.cls_kt = ClassRoom.objects.create(
            class_code='EC101.1', class_name='kinhtevimo.1', subject=self.sub_kt
        )

        self.st1 = Student.objects.create(
            student_code='A48140',
            full_name='Nguyễn Văn An',
            department=self.dept_cntt,
            user=self.student_user,
        )
        self.st2 = Student.objects.create(
            student_code='A48141',
            full_name='Trần Thị Bình',
            department=self.dept_cntt,
        )
        self.st_kt = Student.objects.create(
            student_code='A48142',
            full_name='Lê Kinh Tế',
            department=self.dept_kt,
        )

    def test_tc01_admin_login_and_home(self):
        self.assertTrue(self.client.login(username='admin_test', password='password123'))
        resp = self.client.get(reverse('home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Tài khoản')
        self.assertContains(resp, 'Khoa')

    def test_tc02_wrong_password(self):
        resp = self.client.post(reverse('login'), {'username': 'admin_test', 'password': 'wrong'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Tên đăng nhập hoặc mật khẩu không đúng')

    def test_tc03_student_login_redirect_and_own_scores_only(self):
        Score.objects.create(student=self.st1, classroom=self.cls1, process_score=Decimal('8.0'), exam_score=Decimal('9.0'))
        Score.objects.create(student=self.st2, classroom=self.cls1, process_score=Decimal('5.0'), exam_score=Decimal('5.0'))
        self.client.force_login(self.student_user)
        resp = self.client.get(reverse('home'))
        self.assertRedirects(resp, reverse('my_scores'))
        my_resp = self.client.get(reverse('my_scores'))
        self.assertEqual(my_resp.status_code, 200)
        self.assertEqual(len(my_resp.context['rows']), 1)

    def test_tc04_tc05_student_forbidden_on_admin_urls(self):
        self.client.force_login(self.student_user)
        self.assertEqual(self.client.get(reverse('student_add')).status_code, 403)
        self.assertEqual(self.client.get(reverse('score_entry')).status_code, 403)
        self.assertEqual(self.client.get(reverse('department_list')).status_code, 403)

    def test_tc06_duplicate_student_code(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse('student_add'),
            {
                'student_code': 'A48140',
                'full_name': 'Trùng mã',
                'gender': 'Nam',
                'department': self.dept_cntt.id,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Student.objects.filter(student_code='A48140').count(), 1)

    def test_tc07_search_student_by_partial_name(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('student_list'), {'q': 'Bình'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'A48141')
        self.assertNotContains(resp, 'A48140')

    def test_tc08_delete_department_with_students_or_subjects_blocked(self):
        self.client.force_login(self.admin)
        resp = self.client.post(reverse('department_delete', args=[self.dept_cntt.id]), follow=True)
        self.assertRedirects(resp, reverse('department_list'))
        self.assertTrue(Department.objects.filter(id=self.dept_cntt.id).exists())

    def test_subject_student_and_class_format_validation(self):
        for bad_code in ('abc', 'IT33', 'IT3333', 'I333', '12345'):
            bad_sub = Subject(subject_code=bad_code, subject_name='Sai mã', credits=3, department=self.dept_cntt)
            with self.assertRaises(ValidationError):
                bad_sub.full_clean()

        for bad_sv in ('SV001', 'B48140', 'A4814', 'A481400', 'A4814X'):
            bad_st = Student(student_code=bad_sv, full_name='Sai mã SV', department=self.dept_cntt)
            with self.assertRaises(ValidationError):
                bad_st.full_clean()

        good_st = Student(student_code='A48149', full_name='Hợp lệ', department=self.dept_cntt)
        good_st.full_clean()

        bad_cls = ClassRoom(class_code='WRONG01', class_name='congngheweb.1', subject=self.sub1)
        with self.assertRaises(ValidationError):
            bad_cls.full_clean()

        bad_name = ClassRoom(class_code='IT333.2', class_name='sai ten', subject=self.sub1)
        with self.assertRaises(ValidationError):
            bad_name.full_clean()

        mismatch = ClassRoom(class_code='IT333.2', class_name='congngheweb.3', subject=self.sub1)
        with self.assertRaises(ValidationError):
            mismatch.full_clean()

        good_cls = ClassRoom(class_code='IT333.2', class_name='congngheweb.2', subject=self.sub1)
        good_cls.full_clean()

    def test_class_quick_add_auto_increment_and_preserves_selection(self):
        self.client.force_login(self.admin)
        resp1 = self.client.post(reverse('class_quick_add'), {'subject_id': self.sub1.id, 'next': 'class_list'})
        self.assertRedirects(resp1, f"{reverse('class_list')}?subject={self.sub1.id}")
        self.assertTrue(ClassRoom.objects.filter(class_code='IT333.2', class_name='congngheweb.2').exists())

        resp2 = self.client.post(reverse('class_quick_add'), {'subject_id': self.sub1.id, 'next': 'subject_list'})
        self.assertRedirects(resp2, f"{reverse('subject_list')}?dept={self.sub1.department_id}")
        self.assertTrue(ClassRoom.objects.filter(class_code='IT333.3', class_name='congngheweb.3').exists())

    def test_student_cannot_take_subject_outside_department(self):
        invalid_score = Score(
            student=self.st_kt,
            classroom=self.cls1,
            process_score=Decimal('8.0'),
            exam_score=Decimal('8.0'),
        )
        with self.assertRaises(ValidationError):
            invalid_score.full_clean()

        # In ScoreEntry GET for cls1 (CNTT), st_kt (KT) must not appear
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('score_entry'), {'class': self.cls1.id})
        self.assertContains(resp, 'A48140')
        self.assertNotContains(resp, 'A48142')

    def test_tc09_tc10_score_validation_and_update_or_create(self):
        self.client.force_login(self.admin)
        # TC09: score 11 rejected
        self.client.post(
            reverse('score_entry'),
            {
                'class': self.cls1.id,
                f'process_{self.st1.id}': '11',
                f'exam_{self.st1.id}': '8',
            },
        )
        self.assertEqual(Score.objects.count(), 0)

        # Valid insert
        self.client.post(
            reverse('score_entry'),
            {
                'class': self.cls1.id,
                f'process_{self.st1.id}': '7.0',
                f'exam_{self.st1.id}': '8.0',
            },
        )
        self.assertEqual(Score.objects.count(), 1)

        # TC10: second entry updates existing row
        self.client.post(
            reverse('score_entry'),
            {
                'class': self.cls1.id,
                f'process_{self.st1.id}': '9.0',
                f'exam_{self.st1.id}': '9.5',
            },
        )
        self.assertEqual(Score.objects.count(), 1)
        sc = Score.objects.get(student=self.st1, classroom=self.cls1)
        self.assertEqual(sc.process_score, Decimal('9.00'))

    def test_tc11_stats_and_grade_calculation(self):
        self.assertEqual(final_score(Decimal('9'), Decimal('9.5')), Decimal('9.30'))
        self.assertEqual(grade(Decimal('9.30')), 'A+')
        self.assertEqual(grade(Decimal('8.60')), 'A')
        self.assertEqual(grade(Decimal('8.20')), 'B+')
        self.assertEqual(grade(Decimal('7.50')), 'B')
        self.assertEqual(grade(Decimal('6.70')), 'C+')
        self.assertEqual(grade(Decimal('6.00')), 'C')
        self.assertEqual(grade(Decimal('5.20')), 'D+')
        self.assertEqual(grade(Decimal('4.50')), 'D')
        self.assertEqual(grade(Decimal('3.50')), 'F')
        Score.objects.create(student=self.st1, classroom=self.cls1, process_score=Decimal('9'), exam_score=Decimal('9.5'))
        Score.objects.create(student=self.st2, classroom=self.cls1, process_score=Decimal('3'), exam_score=Decimal('3'))
        agg, dist = stats_by_subject(self.sub1.id)
        self.assertEqual(agg['total'], 2)
        self.assertEqual(agg['passed'], 1)
        self.assertEqual(agg['failed'], 1)
        self.assertEqual(dist['A+'], 1)
        self.assertEqual(dist['F'], 1)

    def test_stats_resets_mismatched_class_and_class_students_page(self):
        self.client.force_login(self.admin)
        # Mismatched class (cls_kt belongs to sub_kt, not sub1) -> should be ignored/reset
        resp = self.client.get(reverse('score_stats'), {'subject': self.sub1.id, 'class': self.cls_kt.id})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['cid'], '')

        # ClassStudentsView: can add st1 (CNTT) to cls1 (CNTT), cannot add st_kt (KT)
        resp_get = self.client.get(reverse('class_students', args=[self.cls1.id]))
        self.assertEqual(resp_get.status_code, 200)
        self.assertContains(resp_get, 'A48140')
        self.assertNotContains(resp_get, 'A48142')

        self.client.post(
            reverse('class_students', args=[self.cls1.id]),
            {'action': 'add', 'student_ids': [self.st1.id, self.st_kt.id]},
        )
        self.assertTrue(Score.objects.filter(student=self.st1, classroom=self.cls1).exists())
        self.assertFalse(Score.objects.filter(student=self.st_kt, classroom=self.cls1).exists())

        # st1 is already in IT333.1 -> cannot be added to IT333.2 (same subject)
        cls2 = ClassRoom.objects.create(class_code='IT333.2', class_name='congngheweb.2', subject=self.sub1)
        with self.assertRaises(ValidationError):
            Score(student=self.st1, classroom=cls2).full_clean()

        resp_cls2 = self.client.get(reverse('class_students', args=[cls2.id]))
        self.assertNotContains(resp_cls2, 'A48140')
        self.assertContains(resp_cls2, 'A48141')

        self.client.post(
            reverse('class_students', args=[cls2.id]),
            {'action': 'add', 'student_ids': [self.st1.id]},
        )
        self.assertFalse(Score.objects.filter(student=self.st1, classroom=cls2).exists())

    def test_integrity_locks_and_partial_scores(self):
        self.client.force_login(self.admin)
        # 1. Subject credits must be 1..10
        with self.assertRaises(ValidationError):
            Subject(subject_code='IT999', subject_name='Zero', credits=0, department=self.dept_cntt).full_clean()

        # 2. Cannot assign admin user to Student.user
        with self.assertRaises(ValidationError):
            Student(student_code='A48199', full_name='Bad User', department=self.dept_cntt, user=self.admin).full_clean()

        # 3. Cannot change Subject code/name/department when it already has ClassRoom
        self.sub1.subject_code = 'IT999'
        with self.assertRaises(ValidationError):
            self.sub1.full_clean()
        self.sub1.subject_code = 'IT333'
        self.sub1.department = self.dept_kt
        with self.assertRaises(ValidationError):
            self.sub1.full_clean()
        self.sub1.department = self.dept_cntt

        # 4. Partial score entry (process_score only, exam_score=None)
        self.client.post(
            reverse('score_entry'),
            {
                'class': self.cls1.id,
                f'process_{self.st1.id}': '8.5',
                f'exam_{self.st1.id}': '',
            },
        )
        sc = Score.objects.get(student=self.st1, classroom=self.cls1)
        self.assertEqual(sc.process_score, Decimal('8.50'))
        self.assertIsNone(sc.exam_score)

        # 5. Cannot change Student department once Student has Score/ClassRoom
        self.st1.department = self.dept_kt
        with self.assertRaises(ValidationError):
            self.st1.full_clean()
        self.st1.department = self.dept_cntt

        # 6. Cannot remove student from ClassStudentsView if they already have a score
        self.client.post(
            reverse('class_students', args=[self.cls1.id]),
            {'action': 'remove', 'score_id': sc.id},
        )
        self.assertTrue(Score.objects.filter(id=sc.id).exists())

        # 7. Cannot delete ClassRoom that has Score (ProtectedError caught)
        resp_del = self.client.post(reverse('class_delete', args=[self.cls1.id]), follow=True)
        self.assertRedirects(resp_del, reverse('class_list'))
        self.assertTrue(ClassRoom.objects.filter(id=self.cls1.id).exists())

    @patch('scores.views.requests.get')
    def test_stats_view_with_api_fallback(self, mock_get):
        import requests
        mock_get.side_effect = requests.RequestException('API offline')
        Score.objects.create(student=self.st1, classroom=self.cls1, process_score=Decimal('8'), exam_score=Decimal('9'))
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('score_stats'), {'subject': self.sub1.id})
        self.assertEqual(resp.status_code, 200)
        self.assertIsNone(resp.context['api'])

    def test_tc12_export_excel(self):
        Score.objects.create(student=self.st1, classroom=self.cls1, process_score=Decimal('8'), exam_score=Decimal('9'))
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('score_export'), {'subject': self.sub1.id})
        self.assertEqual(resp.status_code, 200)
        self.assertIn('spreadsheetml.sheet', resp['Content-Type'])
        wb = load_workbook(BytesIO(resp.content))
        ws = wb.active
        self.assertEqual(ws['B3'].value, 'A48140')
