from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Enrollment, Subject
from apps.academics.serializers import SubjectSerializer
from apps.accounts.permissions import IsAdminOrLecturerRole, IsAdminRole
from .models import Grade, GradeRule
from .serializers import GradeRuleSerializer, ScoreItemInputSerializer
from .services import apply_rule_to_grade


class GradeRuleAPIView(APIView):
    """GET/PUT /api/v1/grading/rules/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        rule = GradeRule.get_active()
        return Response(GradeRuleSerializer(rule).data)

    @transaction.atomic
    def put(self, request):
        rule = GradeRule.get_active()
        serializer = GradeRuleSerializer(rule, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_rule = serializer.save()

        recalculate = bool(request.data.get("recalculate", False))
        recalculated_count = 0
        if recalculate:
            grades = Grade.objects.select_related("enrollment__subject").filter(
                enrollment__subject__is_grade_locked=False
            )
            for g in grades:
                apply_rule_to_grade(g, updated_rule)
                g.save(update_fields=["final_score", "letter_grade", "gpa_4", "is_passed", "updated_at"])
                recalculated_count += 1

        return Response(
            {
                "message": "Đã cập nhật quy tắc tính điểm."
                + (f" Đã tính lại {recalculated_count} bản ghi điểm chưa khóa." if recalculate else ""),
                "rule": GradeRuleSerializer(updated_rule).data,
            }
        )


class SubjectScoresAPIView(APIView):
    """GET/POST /api/v1/grading/subjects/<subject_id>/scores/"""

    permission_classes = [IsAdminOrLecturerRole]

    def _has_subject_access(self, request, subject):
        if request.user.is_admin_role:
            return True
        profile = getattr(request.user, "lecturer_profile", None)
        return bool(profile and subject.lecturer_id == profile.id)

    def get(self, request, subject_id):
        subject = get_object_or_404(Subject.objects.select_related("major", "lecturer"), pk=subject_id)
        if not self._has_subject_access(request, subject):
            return Response(
                {"detail": "Bạn không được phân công phụ trách môn học này."},
                status=status.HTTP_403_FORBIDDEN,
            )
        rule = GradeRule.get_active()
        search = request.query_params.get("search", "").strip()

        enrollments = subject.enrollments.select_related("student", "grade").order_by("student__student_code")
        if search:
            enrollments = enrollments.filter(
                Q(student__student_code__icontains=search) | Q(student__full_name__icontains=search)
            )

        rows = []
        for enr in enrollments:
            grade = getattr(enr, "grade", None)
            rows.append(
                {
                    "enrollment_id": enr.id,
                    "student_id": enr.student_id,
                    "student_code": enr.student.student_code,
                    "full_name": enr.student.full_name,
                    "process_score": float(grade.process_score) if grade and grade.process_score is not None else None,
                    "exam_score": float(grade.exam_score) if grade and grade.exam_score is not None else None,
                    "final_score": float(grade.final_score) if grade and grade.final_score is not None else None,
                    "letter_grade": grade.letter_grade if grade else "",
                    "gpa_4": float(grade.gpa_4) if grade and grade.gpa_4 is not None else None,
                    "is_passed": grade.is_passed if grade else None,
                }
            )

        return Response(
            {
                "subject": SubjectSerializer(subject).data,
                "rule": GradeRuleSerializer(rule).data,
                "rows": rows,
            }
        )

    @transaction.atomic
    def post(self, request, subject_id):
        subject = get_object_or_404(Subject, pk=subject_id)
        if not self._has_subject_access(request, subject):
            return Response(
                {"detail": "Bạn không được phân công phụ trách môn học này."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if subject.is_grade_locked:
            return Response(
                {"detail": "Bảng điểm môn học đã bị khóa. Vui lòng mở khóa trước khi cập nhật điểm."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        scores_data = request.data.get("scores", [])
        if not isinstance(scores_data, list):
            return Response({"detail": "Dữ liệu bảng điểm không hợp lệ."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ScoreItemInputSerializer(data=scores_data, many=True)
        serializer.is_valid(raise_exception=True)

        rule = GradeRule.get_active()
        enrollments_map = {
            e.id: e for e in Enrollment.objects.filter(subject=subject).select_related("grade", "student")
        }

        updated_count = 0
        for item in serializer.validated_data:
            enr = enrollments_map.get(item["enrollment_id"])
            if not enr:
                continue
            grade, _ = Grade.objects.get_or_create(enrollment=enr)
            grade.process_score = item.get("process_score")
            grade.exam_score = item.get("exam_score")
            grade.updated_by = request.user
            apply_rule_to_grade(grade, rule)
            grade.save()
            updated_count += 1

        return Response(
            {
                "message": f"Đã lưu bảng điểm cho {updated_count} sinh viên.",
                "updated_count": updated_count,
            }
        )


class SubjectToggleLockAPIView(APIView):
    """POST /api/v1/grading/subjects/<subject_id>/toggle-lock/"""

    permission_classes = [IsAdminRole]

    def post(self, request, subject_id):
        subject = get_object_or_404(Subject, pk=subject_id)
        subject.is_grade_locked = not subject.is_grade_locked
        if subject.is_grade_locked:
            subject.locked_at = timezone.now()
            subject.locked_by = request.user
        else:
            subject.locked_at = None
            subject.locked_by = None
        subject.save(update_fields=["is_grade_locked", "locked_at", "locked_by"])

        msg = "Đã khóa bảng điểm môn học." if subject.is_grade_locked else "Đã mở khóa bảng điểm môn học."
        return Response(
            {
                "message": msg,
                "is_grade_locked": subject.is_grade_locked,
            }
        )
