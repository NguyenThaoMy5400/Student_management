from decimal import Decimal
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminRole, IsLecturerRole, IsStudentRole
from .models import Enrollment, LecturerProfile, Major, StudentProfile, Subject
from .serializers import (
    EnrollmentRosterSerializer,
    LecturerProfileSerializer,
    LecturerSelfUpdateSerializer,
    MajorSerializer,
    StudentProfileSerializer,
    StudentSelfUpdateSerializer,
    SubjectSerializer,
)


class MajorListCreateAPIView(APIView):
    """GET/POST /api/v1/academics/majors/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = Major.objects.all()
        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(Q(code__icontains=search) | Q(name__icontains=search))
        return Response(MajorSerializer(qs, many=True).data)

    def post(self, request):
        serializer = MajorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        major = serializer.save()
        return Response(
            {"message": "Thêm ngành học thành công.", "major": MajorSerializer(major).data},
            status=status.HTTP_201_CREATED,
        )


class MajorDetailAPIView(APIView):
    """PATCH/DELETE /api/v1/academics/majors/<id>/"""

    permission_classes = [IsAdminRole]

    def patch(self, request, pk):
        major = get_object_or_404(Major, pk=pk)
        serializer = MajorSerializer(major, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response({"message": "Cập nhật ngành học thành công.", "major": MajorSerializer(updated).data})

    def delete(self, request, pk):
        major = get_object_or_404(Major, pk=pk)
        if major.students.exists() or major.subjects.exists():
            major.is_active = False
            major.save(update_fields=["is_active"])
            return Response(
                {
                    "message": "Ngành học đã có sinh viên hoặc môn học liên kết, hệ thống đã chuyển sang ngừng hoạt động.",
                    "archived": True,
                }
            )
        major.delete()
        return Response({"message": "Đã xóa ngành học."})


class StudentListCreateAPIView(APIView):
    """GET/POST /api/v1/academics/students/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = StudentProfile.objects.select_related("major", "user").all()
        search = request.query_params.get("search", "").strip()
        major_id = request.query_params.get("major_id", "").strip()
        is_active = request.query_params.get("is_active", "").strip()

        if search:
            qs = qs.filter(
                Q(student_code__icontains=search)
                | Q(full_name__icontains=search)
                | Q(major__name__icontains=search)
                | Q(major__code__icontains=search)
            )
        if major_id.isdigit():
            qs = qs.filter(major_id=int(major_id))
        if is_active in ("true", "false"):
            qs = qs.filter(is_active=(is_active == "true"))

        return Response(StudentProfileSerializer(qs, many=True).data)

    def post(self, request):
        serializer = StudentProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        student = serializer.save()
        return Response(
            {
                "message": "Thêm hồ sơ sinh viên thành công.",
                "student": StudentProfileSerializer(student).data,
            },
            status=status.HTTP_201_CREATED,
        )


class StudentDetailAPIView(APIView):
    """GET/PATCH/DELETE /api/v1/academics/students/<id>/"""

    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        student = get_object_or_404(StudentProfile.objects.select_related("major", "user"), pk=pk)
        return Response(StudentProfileSerializer(student).data)

    def patch(self, request, pk):
        student = get_object_or_404(StudentProfile, pk=pk)
        serializer = StudentProfileSerializer(student, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(
            {
                "message": "Cập nhật hồ sơ sinh viên thành công.",
                "student": StudentProfileSerializer(updated).data,
            }
        )

    @transaction.atomic
    def delete(self, request, pk):
        student = get_object_or_404(StudentProfile, pk=pk)
        has_records = student.enrollments.exists()
        if has_records:
            student.is_active = False
            student.save(update_fields=["is_active"])
            if student.user:
                student.user.is_active = False
                student.user.save(update_fields=["is_active"])
            return Response(
                {
                    "message": "Sinh viên đã có bản ghi học tập/điểm số. Hệ thống đã vô hiệu hóa (lưu trữ) hồ sơ để giữ toàn vẹn dữ liệu.",
                    "archived": True,
                    "student": StudentProfileSerializer(student).data,
                }
            )
        user = student.user
        student.delete()
        if user and not user.is_superuser:
            user.delete()
        return Response({"message": "Đã xóa vĩnh viễn hồ sơ sinh viên chưa có dữ liệu học tập.", "archived": False})


class LecturerListCreateAPIView(APIView):
    """GET/POST /api/v1/academics/lecturers/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = LecturerProfile.objects.select_related("department", "user").all()
        search = request.query_params.get("search", "").strip()
        department_id = request.query_params.get("department_id", "").strip()
        degree = request.query_params.get("degree", "").strip()
        is_active = request.query_params.get("is_active", "").strip()

        if search:
            qs = qs.filter(
                Q(lecturer_code__icontains=search)
                | Q(full_name__icontains=search)
                | Q(degree__icontains=search)
                | Q(department__name__icontains=search)
                | Q(department__code__icontains=search)
            )
        if department_id.isdigit():
            qs = qs.filter(department_id=int(department_id))
        if degree:
            qs = qs.filter(degree=degree)
        if is_active in ("true", "false"):
            qs = qs.filter(is_active=(is_active == "true"))

        return Response(LecturerProfileSerializer(qs, many=True).data)

    def post(self, request):
        serializer = LecturerProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lecturer = serializer.save()
        return Response(
            {
                "message": "Thêm hồ sơ giảng viên thành công.",
                "lecturer": LecturerProfileSerializer(lecturer).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LecturerDetailAPIView(APIView):
    """GET/PATCH/DELETE /api/v1/academics/lecturers/<id>/"""

    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        lecturer = get_object_or_404(LecturerProfile.objects.select_related("department", "user"), pk=pk)
        return Response(LecturerProfileSerializer(lecturer).data)

    def patch(self, request, pk):
        lecturer = get_object_or_404(LecturerProfile, pk=pk)
        serializer = LecturerProfileSerializer(lecturer, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(
            {
                "message": "Cập nhật hồ sơ giảng viên thành công.",
                "lecturer": LecturerProfileSerializer(updated).data,
            }
        )

    @transaction.atomic
    def delete(self, request, pk):
        lecturer = get_object_or_404(LecturerProfile, pk=pk)
        has_history = lecturer.assigned_subjects.exists() or bool(
            lecturer.user and lecturer.user.updated_grades.exists()
        )
        if has_history:
            lecturer.is_active = False
            lecturer.save(update_fields=["is_active"])
            if lecturer.user:
                lecturer.user.is_active = False
                lecturer.user.save(update_fields=["is_active"])
            return Response(
                {
                    "message": "Giảng viên đã có lịch sử phân công môn học hoặc dữ liệu bảng điểm liên quan. Hệ thống đã vô hiệu hóa (lưu trữ) hồ sơ để giữ toàn vẹn dữ liệu.",
                    "archived": True,
                    "lecturer": LecturerProfileSerializer(lecturer).data,
                }
            )
        user = lecturer.user
        lecturer.delete()
        if user and not user.is_superuser:
            user.delete()
        return Response({"message": "Đã xóa vĩnh viễn hồ sơ giảng viên chưa có dữ liệu liên quan.", "archived": False})


class SubjectListCreateAPIView(APIView):
    """GET/POST /api/v1/academics/subjects/"""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = Subject.objects.select_related("major", "lecturer").all()
        search = request.query_params.get("search", "").strip()
        major_id = request.query_params.get("major_id", "").strip()
        lecturer_id = request.query_params.get("lecturer_id", "").strip()
        if search:
            qs = qs.filter(
                Q(code__icontains=search)
                | Q(name__icontains=search)
                | Q(major__name__icontains=search)
                | Q(lecturer__lecturer_code__icontains=search)
                | Q(lecturer__full_name__icontains=search)
            )
        if major_id.isdigit():
            qs = qs.filter(major_id=int(major_id))
        if lecturer_id == "unassigned":
            qs = qs.filter(lecturer__isnull=True)
        elif lecturer_id.isdigit():
            qs = qs.filter(lecturer_id=int(lecturer_id))
        return Response(SubjectSerializer(qs, many=True).data)

    def post(self, request):
        serializer = SubjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        subject = serializer.save()
        return Response(
            {"message": "Tạo môn học thành công.", "subject": SubjectSerializer(subject).data},
            status=status.HTTP_201_CREATED,
        )


class SubjectDetailAPIView(APIView):
    """GET/PATCH/DELETE /api/v1/academics/subjects/<id>/"""

    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        subject = get_object_or_404(Subject.objects.select_related("major", "lecturer"), pk=pk)
        return Response(SubjectSerializer(subject).data)

    def patch(self, request, pk):
        subject = get_object_or_404(Subject, pk=pk)
        serializer = SubjectSerializer(subject, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response({"message": "Cập nhật môn học thành công.", "subject": SubjectSerializer(updated).data})

    def delete(self, request, pk):
        subject = get_object_or_404(Subject, pk=pk)
        if subject.enrollments.exists():
            return Response(
                {"detail": "Môn học đã có danh sách sinh viên tham gia. Vui lòng xóa sinh viên khỏi môn trước khi xóa môn học."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        subject.delete()
        return Response({"message": "Đã xóa môn học."})


class SubjectAssignLecturerAPIView(APIView):
    """POST /api/v1/academics/subjects/<id>/assign-lecturer/"""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        subject = get_object_or_404(Subject, pk=pk)
        lecturer_id = request.data.get("lecturer_id")
        if not lecturer_id:
            subject.lecturer = None
            subject.save(update_fields=["lecturer"])
            return Response(
                {
                    "message": f"Đã hủy phân công giảng viên cho môn {subject.code}.",
                    "subject": SubjectSerializer(subject).data,
                }
            )
        lecturer = get_object_or_404(LecturerProfile, pk=lecturer_id)
        if not lecturer.is_active:
            return Response(
                {"detail": "Giảng viên đang bị vô hiệu hóa, không thể phân công giảng dạy."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        subject.lecturer = lecturer
        subject.save(update_fields=["lecturer"])
        return Response(
            {
                "message": f"Đã phân công giảng viên {lecturer.full_name} phụ trách môn {subject.code}.",
                "subject": SubjectSerializer(subject).data,
            }
        )


class SubjectRosterAPIView(APIView):
    """GET /api/v1/academics/subjects/<id>/roster/"""

    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        subject = get_object_or_404(Subject.objects.select_related("major"), pk=pk)
        search = request.query_params.get("search", "").strip()

        enrollments = subject.enrollments.select_related("student", "student__major", "grade").all()
        if search:
            enrollments = enrollments.filter(
                Q(student__student_code__icontains=search) | Q(student__full_name__icontains=search)
            )

        enrolled_ids = subject.enrollments.values_list("student_id", flat=True)
        available_qs = StudentProfile.objects.select_related("major").filter(is_active=True).exclude(id__in=enrolled_ids)
        if search:
            available_qs = available_qs.filter(Q(student_code__icontains=search) | Q(full_name__icontains=search))

        return Response(
            {
                "subject": SubjectSerializer(subject).data,
                "enrolled": EnrollmentRosterSerializer(enrollments, many=True).data,
                "available": StudentProfileSerializer(available_qs[:100], many=True).data,
            }
        )


class SubjectRosterAddAPIView(APIView):
    """POST /api/v1/academics/subjects/<id>/roster/add/"""

    permission_classes = [IsAdminRole]

    @transaction.atomic
    def post(self, request, pk):
        subject = get_object_or_404(Subject, pk=pk)
        student_ids = request.data.get("student_ids")
        if student_ids is None and request.data.get("student_id") is not None:
            student_ids = [request.data.get("student_id")]
        if not isinstance(student_ids, list) or not student_ids:
            return Response({"detail": "Vui lòng chọn ít nhất một sinh viên."}, status=status.HTTP_400_BAD_REQUEST)

        students = StudentProfile.objects.filter(id__in=student_ids, is_active=True)
        added = 0
        for student in students:
            _, created = Enrollment.objects.get_or_create(subject=subject, student=student)
            if created:
                added += 1

        return Response(
            {
                "message": f"Đã thêm {added} sinh viên vào danh sách môn {subject.code}.",
                "added_count": added,
            }
        )


class SubjectRosterRemoveAPIView(APIView):
    """DELETE /api/v1/academics/subjects/<id>/roster/remove/<student_id>/"""

    permission_classes = [IsAdminRole]

    def delete(self, request, pk, student_id):
        subject = get_object_or_404(Subject, pk=pk)
        if subject.is_grade_locked:
            return Response(
                {"detail": "Bảng điểm môn học đang bị khóa, không thể xóa sinh viên khỏi danh sách."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        enrollment = get_object_or_404(Enrollment, subject=subject, student_id=student_id)
        grade = getattr(enrollment, "grade", None)
        force = request.query_params.get("force") == "true"
        if grade and (grade.process_score is not None or grade.exam_score is not None) and not force:
            return Response(
                {"detail": "Sinh viên đã có điểm ở môn học này. Xác nhận xóa bắt buộc nếu muốn xóa kèm điểm."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        enrollment.delete()
        return Response({"message": "Đã xóa sinh viên khỏi danh sách môn học."})


class StudentMeProfileAPIView(APIView):
    """GET/PATCH /api/v1/academics/me/profile/"""

    permission_classes = [IsStudentRole]

    def get(self, request):
        profile = getattr(request.user, "student_profile", None)
        if not profile:
            return Response({"detail": "Tài khoản chưa liên kết hồ sơ sinh viên."}, status=status.HTTP_404_NOT_FOUND)
        return Response(StudentProfileSerializer(profile).data)

    def patch(self, request):
        profile = getattr(request.user, "student_profile", None)
        if not profile:
            return Response({"detail": "Tài khoản chưa liên kết hồ sơ sinh viên."}, status=status.HTTP_404_NOT_FOUND)
        serializer = StudentSelfUpdateSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(
            {
                "message": "Cập nhật thông tin liên hệ thành công.",
                "profile": StudentProfileSerializer(updated).data,
            }
        )


class StudentCurriculumResultsAPIView(APIView):
    """GET /api/v1/academics/me/curriculum-results/

    Trả về toàn bộ môn học thuộc ngành của sinh viên, đối chiếu điểm riêng của sinh viên đó.
    """

    permission_classes = [IsStudentRole]

    def get(self, request):
        profile = getattr(request.user, "student_profile", None)
        if not profile:
            return Response({"detail": "Tài khoản chưa liên kết hồ sơ sinh viên."}, status=status.HTTP_404_NOT_FOUND)

        search = request.query_params.get("search", "").strip().lower()
        status_filter = request.query_params.get("status", "all").strip()

        subjects = Subject.objects.filter(major=profile.major).order_by("code")
        enrollments = {
            e.subject_id: e
            for e in Enrollment.objects.filter(student=profile).select_related("grade")
        }

        items = []
        graded_count = 0
        ungraded_count = 0
        total_credits_graded = 0
        passed_credits = 0
        weighted_gpa_sum = Decimal("0.00")

        for subj in subjects:
            enrollment = enrollments.get(subj.id)
            grade = getattr(enrollment, "grade", None) if enrollment else None
            has_grade = bool(
                grade
                and (
                    grade.process_score is not None
                    or grade.exam_score is not None
                    or grade.final_score is not None
                )
            )
            if has_grade:
                graded_count += 1
                if grade.final_score is not None and grade.gpa_4 is not None:
                    total_credits_graded += subj.credits
                    weighted_gpa_sum += Decimal(str(grade.gpa_4)) * subj.credits
                    if grade.is_passed:
                        passed_credits += subj.credits
            else:
                ungraded_count += 1

            row = {
                "subject_id": subj.id,
                "subject_code": subj.code,
                "subject_name": subj.name,
                "credits": subj.credits,
                "has_grade": has_grade,
                "process_score": float(grade.process_score) if has_grade and grade.process_score is not None else None,
                "exam_score": float(grade.exam_score) if has_grade and grade.exam_score is not None else None,
                "final_score": float(grade.final_score) if has_grade and grade.final_score is not None else None,
                "letter_grade": grade.letter_grade if has_grade else None,
                "gpa_4": float(grade.gpa_4) if has_grade and grade.gpa_4 is not None else None,
                "is_passed": grade.is_passed if has_grade else None,
            }

            if search and search not in subj.code.lower() and search not in subj.name.lower():
                continue
            if status_filter == "graded" and not has_grade:
                continue
            if status_filter == "ungraded" and has_grade:
                continue
            items.append(row)

        cumulative_gpa_4 = (
            round(float(weighted_gpa_sum / total_credits_graded), 2) if total_credits_graded > 0 else None
        )

        return Response(
            {
                "major_code": profile.major.code,
                "major_name": profile.major.name,
                "total_subjects": subjects.count(),
                "graded_count": graded_count,
                "ungraded_count": ungraded_count,
                "passed_credits": passed_credits,
                "cumulative_gpa_4": cumulative_gpa_4,
                "items": items,
            }
        )


class LecturerMeProfileAPIView(APIView):
    """GET/PATCH /api/v1/academics/lecturer/me/profile/"""

    permission_classes = [IsLecturerRole]

    def get(self, request):
        profile = getattr(request.user, "lecturer_profile", None)
        if not profile:
            return Response({"detail": "Tài khoản chưa liên kết hồ sơ giảng viên."}, status=status.HTTP_404_NOT_FOUND)
        return Response(LecturerProfileSerializer(profile).data)

    def patch(self, request):
        profile = getattr(request.user, "lecturer_profile", None)
        if not profile:
            return Response({"detail": "Tài khoản chưa liên kết hồ sơ giảng viên."}, status=status.HTTP_404_NOT_FOUND)
        serializer = LecturerSelfUpdateSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(
            {
                "message": "Cập nhật thông tin liên hệ thành công.",
                "profile": LecturerProfileSerializer(updated).data,
            }
        )


class LecturerMySubjectsAPIView(APIView):
    """GET /api/v1/academics/lecturer/me/subjects/ - Môn học được Admin phân công."""

    permission_classes = [IsLecturerRole]

    def get(self, request):
        profile = getattr(request.user, "lecturer_profile", None)
        if not profile:
            return Response({"detail": "Tài khoản chưa liên kết hồ sơ giảng viên."}, status=status.HTTP_404_NOT_FOUND)

        search = request.query_params.get("search", "").strip()
        qs = Subject.objects.select_related("major", "lecturer").filter(lecturer=profile).order_by("code")
        if search:
            qs = qs.filter(Q(code__icontains=search) | Q(name__icontains=search))
        return Response(SubjectSerializer(qs, many=True).data)


class LecturerSubjectRosterAPIView(APIView):
    """GET /api/v1/academics/lecturer/subjects/<pk>/roster/ - Danh sách SV thuộc môn được phân công."""

    permission_classes = [IsLecturerRole]

    def get(self, request, pk):
        profile = getattr(request.user, "lecturer_profile", None)
        if not profile:
            return Response({"detail": "Tài khoản chưa liên kết hồ sơ giảng viên."}, status=status.HTTP_404_NOT_FOUND)

        subject = get_object_or_404(Subject.objects.select_related("major", "lecturer"), pk=pk)
        if subject.lecturer_id != profile.id:
            return Response(
                {"detail": "Bạn không được phân công giảng dạy môn học này."},
                status=status.HTTP_403_FORBIDDEN,
            )

        search = request.query_params.get("search", "").strip()
        enrollments = subject.enrollments.select_related("student", "student__major", "grade").all()
        if search:
            enrollments = enrollments.filter(
                Q(student__student_code__icontains=search)
                | Q(student__full_name__icontains=search)
                | Q(student__major__name__icontains=search)
            )

        return Response(
            {
                "subject": SubjectSerializer(subject).data,
                "students": EnrollmentRosterSerializer(enrollments, many=True).data,
            }
        )
