from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from openpyxl import Workbook
from openpyxl.styles import Font

from accounts.mixins import RoleRequiredMixin
from catalog.models import ClassRoom, Student, Subject

from .models import Score
from .services import final_score, grade, stats_by_subject


class ScoreEntry(RoleRequiredMixin, View):
    required = 'is_admin_role'

    def get(self, request):
        classes = ClassRoom.objects.select_related('subject', 'subject__department').all()
        ctx = {
            'classes': classes,
        }
        cid = request.GET.get('class', '').strip()
        if not cid and classes.exists():
            cid = str(classes.first().id)
        if cid:
            classroom = get_object_or_404(
                ClassRoom.objects.select_related('subject', 'subject__department'),
                pk=cid,
            )
            existing = {
                s.student_id: s
                for s in Score.objects.filter(classroom_id=cid).select_related('student')
            }
            if existing:
                students = sorted(
                    (s.student for s in existing.values()),
                    key=lambda st: st.student_code,
                )
            else:
                other_class_students = Score.objects.filter(
                    classroom__subject_id=classroom.subject_id
                ).values_list('student_id', flat=True)
                students = (
                    Student.objects.filter(department_id=classroom.subject.department_id)
                    .exclude(id__in=other_class_students)
                    .order_by('student_code')
                )
            rows = []
            for st in students:
                sc = existing.get(st.id)
                f = (
                    final_score(sc.process_score, sc.exam_score)
                    if sc and sc.process_score is not None and sc.exam_score is not None
                    else None
                )
                rows.append((st, sc, f, grade(f) if f is not None else None))
            ctx['rows'] = rows
            ctx['classroom'] = classroom
            ctx['cid'] = cid
        return render(request, 'scores/entry.html', ctx)

    def post(self, request):
        cid = request.POST.get('class', '').strip()
        if not cid:
            messages.error(request, 'Vui lòng chọn lớp học phần.')
            return redirect('score_entry')

        classroom = get_object_or_404(
            ClassRoom.objects.select_related('subject', 'subject__department'),
            pk=cid,
        )
        other_class_students = set(
            Score.objects.filter(classroom__subject_id=classroom.subject_id)
            .exclude(classroom_id=classroom.id)
            .values_list('student_id', flat=True)
        )
        eligible_students = Student.objects.filter(
            department_id=classroom.subject.department_id
        ).exclude(id__in=other_class_students)

        errors = []
        for st in eligible_students:
            p_raw = request.POST.get(f'process_{st.id}', '').strip()
            e_raw = request.POST.get(f'exam_{st.id}', '').strip()
            if not p_raw and not e_raw:
                continue
            try:
                p = Decimal(p_raw) if p_raw else None
                e = Decimal(e_raw) if e_raw else None
                if p is not None and not (Decimal('0') <= p <= Decimal('10')):
                    raise InvalidOperation
                if e is not None and not (Decimal('0') <= e <= Decimal('10')):
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                errors.append(st.student_code)
                continue
            Score.objects.update_or_create(
                student=st,
                classroom=classroom,
                defaults={'process_score': p, 'exam_score': e},
            )
        if errors:
            messages.error(
                request,
                'Điểm không hợp lệ (giá trị phải từ 0 đến 10): ' + ', '.join(errors),
            )
        else:
            messages.success(request, 'Đã lưu điểm.')
        return redirect(f'{request.path}?class={cid}')


@login_required
def my_scores(request):
    if not request.user.is_student_role:
        return redirect('home')
    rows = []
    qs = Score.objects.filter(student__user=request.user).select_related(
        'classroom', 'classroom__subject', 'classroom__subject__department'
    )
    for sc in qs:
        if sc.process_score is not None and sc.exam_score is not None:
            f = final_score(sc.process_score, sc.exam_score)
            rows.append({
                'classroom': sc.classroom,
                'subject': sc.classroom.subject,
                'sc': sc,
                'final': f,
                'grade': grade(f),
                'passed': f >= Decimal('4.0'),
            })
    return render(request, 'scores/my_scores.html', {'rows': rows})


class ScoreStats(RoleRequiredMixin, View):
    required = 'is_admin_role'

    def get(self, request):
        subjects = Subject.objects.select_related('department').all()
        sid = request.GET.get('subject', '').strip()
        if not sid and subjects.exists():
            sid = str(subjects.first().id)
        cid = request.GET.get('class', '').strip()
        classes_qs = ClassRoom.objects.select_related('subject')
        if sid:
            classes_qs = classes_qs.filter(subject_id=sid)
            if cid and not classes_qs.filter(id=cid).exists():
                cid = ''
        ctx = {
            'classes': classes_qs,
            'subjects': subjects,
        }
        if sid:
            ctx['agg'], ctx['dist'] = stats_by_subject(sid, cid or None)
            ctx.update(sid=sid, cid=cid)
            try:
                params = {'class_id': cid} if cid else None
                resp = requests.get(
                    f'{settings.FASTAPI_BASE_URL}/api/stats/{sid}',
                    params=params,
                    timeout=2,
                )
                resp.raise_for_status()
                ctx['api'] = resp.json()
            except requests.RequestException:
                ctx['api'] = None
        return render(request, 'scores/stats.html', ctx)


class ExportExcel(RoleRequiredMixin, View):
    required = 'is_admin_role'

    def get(self, request):
        sid = request.GET.get('subject', '').strip()
        cid = request.GET.get('class', '').strip()
        if not sid:
            messages.error(request, 'Vui lòng chọn môn học trước khi xuất báo cáo.')
            return redirect('score_stats')

        qs = (
            Score.objects.filter(
                classroom__subject_id=sid,
                process_score__isnull=False,
                exam_score__isnull=False,
            )
            .select_related('student', 'student__department', 'classroom', 'classroom__subject')
            .order_by('student__student_code')
        )
        if cid:
            qs = qs.filter(classroom_id=cid)

        wb = Workbook()
        ws = wb.active
        ws.title = 'Báo cáo'
        ws.append(['BẢNG ĐIỂM SINH VIÊN'])
        ws['A1'].font = Font(bold=True, size=14)
        ws.append(['STT', 'Mã SV', 'Họ tên', 'Khoa', 'Lớp HP', 'Điểm QT', 'Điểm thi', 'Tổng kết', 'Điểm chữ'])
        for cell in ws[2]:
            cell.font = Font(bold=True)

        for i, s in enumerate(qs, 1):
            f = final_score(s.process_score, s.exam_score)
            ws.append([
                i,
                s.student.student_code,
                s.student.full_name,
                s.student.department.dept_name,
                s.classroom.class_code,
                float(s.process_score),
                float(s.exam_score),
                float(f),
                grade(f),
            ])

        resp = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        resp['Content-Disposition'] = 'attachment; filename=bao_cao_diem.xlsx'
        wb.save(resp)
        return resp
