from django.contrib import messages
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from accounts.mixins import RoleRequiredMixin
from scores.models import Score

from .forms import ClassRoomForm, DepartmentForm, StudentForm, SubjectForm
from .models import ClassRoom, Department, Student, Subject


class DepartmentList(RoleRequiredMixin, ListView):
    required = 'is_admin_role'
    model = Department
    template_name = 'catalog/department_list.html'
    paginate_by = 15


class DepartmentCreate(RoleRequiredMixin, CreateView):
    required = 'is_admin_role'
    model = Department
    form_class = DepartmentForm
    template_name = 'form.html'
    success_url = reverse_lazy('department_list')
    extra_context = {'title': 'Thêm khoa', 'back_url': 'department_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã lưu thông tin khoa.')
        return super().form_valid(form)


class DepartmentUpdate(RoleRequiredMixin, UpdateView):
    required = 'is_admin_role'
    model = Department
    form_class = DepartmentForm
    template_name = 'form.html'
    success_url = reverse_lazy('department_list')
    extra_context = {'title': 'Cập nhật khoa', 'back_url': 'department_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã cập nhật thông tin khoa.')
        return super().form_valid(form)


class DepartmentDelete(RoleRequiredMixin, DeleteView):
    required = 'is_admin_role'
    model = Department
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('department_list')
    extra_context = {'title': 'Xóa khoa', 'back_url': 'department_list'}

    def form_valid(self, form):
        try:
            resp = super().form_valid(form)
            messages.success(self.request, 'Đã xóa khoa.')
            return resp
        except ProtectedError:
            messages.error(self.request, 'Khoa đang có môn học hoặc sinh viên, không thể xóa.')
            return redirect('department_list')


class StudentList(RoleRequiredMixin, ListView):
    required = 'is_admin_role'
    model = Student
    template_name = 'catalog/student_list.html'
    paginate_by = 15

    def get_queryset(self):
        qs = Student.objects.select_related('department')
        q = self.request.GET.get('q', '').strip()
        if 'dept' in self.request.GET:
            dept = self.request.GET.get('dept', '').strip()
        else:
            first_dept = Department.objects.first()
            dept = str(first_dept.id) if first_dept else ''
        self.selected_dept = dept
        if q:
            qs = qs.filter(Q(student_code__icontains=q) | Q(full_name__icontains=q))
        if dept:
            qs = qs.filter(department_id=dept)
        return qs.order_by('student_code')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['departments'] = Department.objects.all()
        ctx['selected_dept'] = getattr(self, 'selected_dept', '')
        return ctx


class StudentCreate(RoleRequiredMixin, CreateView):
    required = 'is_admin_role'
    model = Student
    form_class = StudentForm
    template_name = 'form.html'
    success_url = reverse_lazy('student_list')
    extra_context = {'title': 'Thêm sinh viên', 'back_url': 'student_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã lưu thông tin sinh viên.')
        return super().form_valid(form)


class StudentUpdate(RoleRequiredMixin, UpdateView):
    required = 'is_admin_role'
    model = Student
    form_class = StudentForm
    template_name = 'form.html'
    success_url = reverse_lazy('student_list')
    extra_context = {'title': 'Cập nhật sinh viên', 'back_url': 'student_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã cập nhật thông tin sinh viên.')
        return super().form_valid(form)


class StudentDelete(RoleRequiredMixin, DeleteView):
    required = 'is_admin_role'
    model = Student
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('student_list')
    extra_context = {'title': 'Xóa sinh viên', 'back_url': 'student_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã xóa sinh viên.')
        return super().form_valid(form)


class ClassList(RoleRequiredMixin, ListView):
    required = 'is_admin_role'
    model = ClassRoom
    template_name = 'catalog/class_list.html'
    paginate_by = 15

    def get_queryset(self):
        return ClassRoom.objects.select_related('subject', 'subject__department').order_by('class_code')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        subjects = Subject.objects.select_related('department').order_by('subject_code')
        selected_subject = self.request.GET.get('subject', '').strip()
        if not selected_subject and subjects.exists():
            selected_subject = str(subjects.first().id)
        ctx['subjects'] = subjects
        ctx['selected_subject'] = selected_subject
        return ctx


class ClassQuickAdd(RoleRequiredMixin, View):
    """Tạo nhanh lớp học phần mới với mã và tên tự tăng (+1), không cho sửa tay."""

    required = 'is_admin_role'

    def post(self, request):
        subject_id = request.POST.get('subject_id', '').strip()
        next_url = request.POST.get('next', 'class_list')
        if not subject_id:
            messages.error(request, 'Vui lòng chọn học phần để thêm lớp.')
            return redirect(next_url)

        subject = get_object_or_404(Subject, pk=subject_id)
        class_code, class_name = ClassRoom.next_class_info(subject)
        ClassRoom.objects.create(
            subject=subject,
            class_code=class_code,
            class_name=class_name,
        )
        messages.success(
            request,
            f'Đã thêm lớp học phần {class_code} ({class_name}).',
        )
        if next_url == 'class_list':
            return redirect(f"{reverse('class_list')}?subject={subject.id}")
        if next_url == 'subject_list':
            return redirect(f"{reverse('subject_list')}?dept={subject.department_id}")
        return redirect(next_url)


class ClassStudentsView(RoleRequiredMixin, View):
    """Quản lý danh sách sinh viên (cùng khoa) được chỉ định vào một lớp học phần."""

    required = 'is_admin_role'

    def get(self, request, pk):
        classroom = get_object_or_404(
            ClassRoom.objects.select_related('subject', 'subject__department'),
            pk=pk,
        )
        enrolled_scores = (
            Score.objects.filter(classroom=classroom)
            .select_related('student')
            .order_by('student__student_code')
        )
        # Loại bỏ các sinh viên đã học lớp này HOẶC đã học lớp khác của cùng học phần
        subject_enrolled_ids = Score.objects.filter(
            classroom__subject_id=classroom.subject_id
        ).values_list('student_id', flat=True)
        available_students = (
            Student.objects.filter(department_id=classroom.subject.department_id)
            .exclude(id__in=subject_enrolled_ids)
            .order_by('student_code')
        )
        return render(
            request,
            'catalog/class_students.html',
            {
                'classroom': classroom,
                'enrolled_scores': enrolled_scores,
                'available_students': available_students,
            },
        )

    def post(self, request, pk):
        classroom = get_object_or_404(
            ClassRoom.objects.select_related('subject', 'subject__department'),
            pk=pk,
        )
        action = request.POST.get('action', 'add')
        if action == 'remove':
            score_id = request.POST.get('score_id')
            sc = Score.objects.filter(id=score_id, classroom=classroom).first()
            if sc:
                if sc.process_score is not None or sc.exam_score is not None:
                    messages.error(request, 'Không thể xóa sinh viên đã có điểm khỏi lớp học phần.')
                else:
                    sc.delete()
                    messages.success(request, 'Đã xóa sinh viên khỏi lớp học phần.')
            return redirect('class_students', pk=pk)

        student_ids = request.POST.getlist('student_ids')
        already_in_subject = set(
            Score.objects.filter(classroom__subject_id=classroom.subject_id)
            .values_list('student_id', flat=True)
        )
        eligible = Student.objects.filter(
            id__in=student_ids,
            department_id=classroom.subject.department_id,
        ).exclude(id__in=already_in_subject)
        added_count = 0
        for st in eligible:
            _, created = Score.objects.get_or_create(student=st, classroom=classroom)
            if created:
                added_count += 1
        skipped_count = len(student_ids) - added_count
        if added_count:
            messages.success(request, f'Đã thêm {added_count} sinh viên vào lớp {classroom.class_code}.')
        if skipped_count > 0 and added_count == 0:
            messages.warning(request, 'Sinh viên đã chọn đang thuộc lớp học phần khác của cùng học phần hoặc không hợp lệ.')
        elif not student_ids:
            messages.info(request, 'Chưa có sinh viên nào được chọn.')
        return redirect('class_students', pk=pk)


class ClassCreate(RoleRequiredMixin, CreateView):
    required = 'is_admin_role'
    model = ClassRoom
    form_class = ClassRoomForm
    template_name = 'form.html'
    success_url = reverse_lazy('class_list')
    extra_context = {'title': 'Thêm lớp học phần', 'back_url': 'class_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã lưu thông tin lớp học phần.')
        return super().form_valid(form)


class ClassUpdate(RoleRequiredMixin, UpdateView):
    required = 'is_admin_role'
    model = ClassRoom
    form_class = ClassRoomForm
    template_name = 'form.html'
    success_url = reverse_lazy('class_list')
    extra_context = {'title': 'Cập nhật lớp học phần', 'back_url': 'class_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã cập nhật lớp học phần.')
        return super().form_valid(form)


class ClassDelete(RoleRequiredMixin, DeleteView):
    required = 'is_admin_role'
    model = ClassRoom
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('class_list')
    extra_context = {'title': 'Xóa lớp học phần', 'back_url': 'class_list'}

    def form_valid(self, form):
        try:
            resp = super().form_valid(form)
            messages.success(self.request, 'Đã xóa lớp học phần.')
            return resp
        except ProtectedError:
            messages.error(self.request, 'Lớp học phần đang có dữ liệu điểm, không thể xóa.')
            return redirect('class_list')


class SubjectList(RoleRequiredMixin, ListView):
    required = 'is_admin_role'
    model = Subject
    template_name = 'catalog/subject_list.html'
    paginate_by = 15

    def get_queryset(self):
        qs = Subject.objects.select_related('department').order_by('subject_code')
        if 'dept' in self.request.GET:
            dept = self.request.GET.get('dept', '').strip()
        else:
            first_dept = Department.objects.first()
            dept = str(first_dept.id) if first_dept else ''
        self.selected_dept = dept
        if dept:
            qs = qs.filter(department_id=dept)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['departments'] = Department.objects.all()
        ctx['selected_dept'] = getattr(self, 'selected_dept', '')
        return ctx


class SubjectCreate(RoleRequiredMixin, CreateView):
    required = 'is_admin_role'
    model = Subject
    form_class = SubjectForm
    template_name = 'form.html'
    success_url = reverse_lazy('subject_list')
    extra_context = {'title': 'Thêm môn học', 'back_url': 'subject_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã lưu thông tin môn học.')
        return super().form_valid(form)


class SubjectUpdate(RoleRequiredMixin, UpdateView):
    required = 'is_admin_role'
    model = Subject
    form_class = SubjectForm
    template_name = 'form.html'
    success_url = reverse_lazy('subject_list')
    extra_context = {'title': 'Cập nhật môn học', 'back_url': 'subject_list'}

    def form_valid(self, form):
        messages.success(self.request, 'Đã cập nhật môn học.')
        return super().form_valid(form)


class SubjectDelete(RoleRequiredMixin, DeleteView):
    required = 'is_admin_role'
    model = Subject
    template_name = 'confirm_delete.html'
    success_url = reverse_lazy('subject_list')
    extra_context = {'title': 'Xóa môn học', 'back_url': 'subject_list'}

    def form_valid(self, form):
        try:
            resp = super().form_valid(form)
            messages.success(self.request, 'Đã xóa môn học.')
            return resp
        except ProtectedError:
            messages.error(self.request, 'Môn học đang có lớp học phần, không thể xóa.')
            return redirect('subject_list')
