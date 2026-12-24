from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import StudentProfile, Subject
from apps.academics.serializers import SubjectSerializer
from apps.accounts.permissions import IsAdminRole, IsLecturerRole
from .services import (
    export_report_excel,
    export_report_pdf,
    export_roster_excel,
    export_roster_pdf,
    get_dashboard_metrics,
    get_report_data,
    get_subject_analytics,
)


def _parse_report_filters(request):
    subject_id = request.query_params.get("subject_id", "").strip()
    student_id = request.query_params.get("student_id", "").strip()
    search = request.query_params.get("search", "").strip()
    return (
        int(subject_id) if subject_id.isdigit() else None,
        int(student_id) if student_id.isdigit() else None,
        search,
    )


def _build_export_title(subject_id, student_id):
    if subject_id:
        subj = Subject.objects.filter(pk=subject_id).first()
        if subj:
            return f"BẢNG ĐIỂM MÔN HỌC: [{subj.code}] {subj.name}"
    if student_id:
        stu = StudentProfile.objects.filter(pk=student_id).first()
        if stu:
            return f"BÁO CÁO KẾT QUẢ SINH VIÊN: {stu.student_code} - {stu.full_name}"
    return "BÁO CÁO THỐNG KÊ KẾT QUẢ HỌC TẬP"


class DashboardMetricsAPIView(APIView):
    """GET /api/v1/reports/dashboard/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        return Response(get_dashboard_metrics())


class ReportSummaryAPIView(APIView):
    """GET /api/v1/reports/summary/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        subject_id, student_id, search = _parse_report_filters(request)
        return Response(get_report_data(subject_id=subject_id, student_id=student_id, search=search))


class ReportExportExcelAPIView(APIView):
    """GET /api/v1/reports/export/excel/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        subject_id, student_id, search = _parse_report_filters(request)
        report_data = get_report_data(subject_id=subject_id, student_id=student_id, search=search)
        title = _build_export_title(subject_id, student_id)
        buffer = export_report_excel(report_data, title=title)
        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="bao_cao_diem_gradeportal.xlsx"'
        return response


class ReportExportPDFAPIView(APIView):
    """GET /api/v1/reports/export/pdf/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        subject_id, student_id, search = _parse_report_filters(request)
        report_data = get_report_data(subject_id=subject_id, student_id=student_id, search=search)
        title = _build_export_title(subject_id, student_id)
        buffer = export_report_pdf(report_data, title=title)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="bao_cao_diem_gradeportal.pdf"'
        return response


def _get_lecturer_assigned_subject(request, subject_id):
    profile = getattr(request.user, "lecturer_profile", None)
    subject = get_object_or_404(Subject.objects.select_related("major", "lecturer"), pk=subject_id)
    if not profile or subject.lecturer_id != profile.id:
        return None, Response(
            {"detail": "Bạn không được phân công phụ trách môn học này."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return subject, None


class LecturerSubjectStatsAPIView(APIView):
    """GET /api/v1/reports/lecturer/subjects/<subject_id>/stats/"""

    permission_classes = [IsLecturerRole]

    def get(self, request, subject_id):
        subject, err = _get_lecturer_assigned_subject(request, subject_id)
        if err:
            return err
        analytics = get_subject_analytics(subject.id)
        return Response(
            {
                "subject": SubjectSerializer(subject).data,
                **analytics,
            }
        )


class LecturerSubjectExportExcelAPIView(APIView):
    """GET /api/v1/reports/lecturer/subjects/<subject_id>/export/excel/?mode=scores|roster"""

    permission_classes = [IsLecturerRole]

    def get(self, request, subject_id):
        subject, err = _get_lecturer_assigned_subject(request, subject_id)
        if err:
            return err
        mode = request.query_params.get("mode", "scores")
        if mode == "roster":
            buffer = export_roster_excel(subject)
            filename = f"danh_sach_sv_{subject.code}.xlsx"
        else:
            report_data = get_report_data(subject_id=subject.id)
            title = f"BẢNG ĐIỂM MÔN HỌC: [{subject.code}] {subject.name}"
            buffer = export_report_excel(report_data, title=title)
            filename = f"bang_diem_{subject.code}.xlsx"

        response = HttpResponse(
            buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class LecturerSubjectExportPDFAPIView(APIView):
    """GET /api/v1/reports/lecturer/subjects/<subject_id>/export/pdf/?mode=scores|roster"""

    permission_classes = [IsLecturerRole]

    def get(self, request, subject_id):
        subject, err = _get_lecturer_assigned_subject(request, subject_id)
        if err:
            return err
        mode = request.query_params.get("mode", "scores")
        if mode == "roster":
            buffer = export_roster_pdf(subject)
            filename = f"danh_sach_sv_{subject.code}.pdf"
        else:
            report_data = get_report_data(subject_id=subject.id)
            title = f"BẢNG ĐIỂM MÔN HỌC: [{subject.code}] {subject.name}"
            buffer = export_report_pdf(report_data, title=title)
            filename = f"bang_diem_{subject.code}.pdf"

        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
