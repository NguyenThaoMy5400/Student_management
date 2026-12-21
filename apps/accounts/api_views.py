from django.contrib.auth import login, logout, update_session_auth_hash
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsActiveUser, IsAdminRole
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    ResetPasswordSerializer,
    UserCreateSerializer,
    UserSerializer,
    UserUpdateSerializer,
)


class LoginAPIView(APIView):
    """POST /api/v1/accounts/login/ - Authenticate active Admin or Student."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        login(request, user)
        if user.is_admin_role:
            redirect_url = "/reports/dashboard/"
        elif user.is_lecturer_role:
            redirect_url = "/academics/lecturer/"
        else:
            redirect_url = "/academics/student/"
        return Response(
            {
                "message": "Đăng nhập thành công.",
                "user": UserSerializer(user).data,
                "redirect_url": redirect_url,
            }
        )


class LogoutAPIView(APIView):
    """POST /api/v1/accounts/logout/"""

    permission_classes = [AllowAny]

    def post(self, request):
        logout(request)
        return Response({"message": "Đã đăng xuất thành công."})


class MeAPIView(APIView):
    """GET /api/v1/accounts/me/ - Return current authenticated user."""

    permission_classes = [IsActiveUser]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ChangePasswordAPIView(APIView):
    """POST /api/v1/accounts/me/change-password/"""

    permission_classes = [IsActiveUser]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        update_session_auth_hash(request, request.user)
        return Response({"message": "Đổi mật khẩu thành công."})


class AccountListCreateAPIView(APIView):
    """GET/POST /api/v1/accounts/ - Admin account listing & creation."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        qs = User.objects.select_related("student_profile", "lecturer_profile").all()
        search = request.query_params.get("search", "").strip()
        role = request.query_params.get("role", "").strip()
        is_active = request.query_params.get("is_active", "").strip()

        if search:
            qs = qs.filter(
                Q(username__icontains=search)
                | Q(full_name__icontains=search)
                | Q(email__icontains=search)
                | Q(student_profile__student_code__icontains=search)
                | Q(lecturer_profile__lecturer_code__icontains=search)
            )
        if role in (User.Role.ADMIN, User.Role.LECTURER, User.Role.STUDENT):
            qs = qs.filter(role=role)
        if is_active in ("true", "false"):
            qs = qs.filter(is_active=(is_active == "true"))

        return Response(UserSerializer(qs, many=True).data)

    def post(self, request):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"message": "Tạo tài khoản thành công.", "account": UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


class AccountDetailAPIView(APIView):
    """GET/PATCH/DELETE /api/v1/accounts/<id>/"""

    permission_classes = [IsAdminRole]

    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        return Response(UserSerializer(user).data)

    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.id == request.user.id and request.data.get("is_active") is False:
            return Response(
                {"detail": "Không thể tự khóa tài khoản đang đăng nhập."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = UserUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response({"message": "Cập nhật tài khoản thành công.", "account": UserSerializer(updated).data})

    @transaction.atomic
    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.id == request.user.id:
            return Response(
                {"detail": "Không thể xóa tài khoản đang đăng nhập."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.is_superuser:
            return Response(
                {"detail": "Không thể xóa tài khoản Quản trị tối cao (superuser)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if hasattr(user, "student_profile") and user.student_profile.enrollments.exists():
            user.is_active = False
            user.save(update_fields=["is_active"])
            return Response(
                {
                    "message": "Tài khoản gắn với sinh viên đã có dữ liệu học tập, hệ thống đã chuyển sang trạng thái khóa thay vì xóa.",
                    "archived": True,
                }
            )
        if hasattr(user, "lecturer_profile") and (
            user.lecturer_profile.assigned_subjects.exists() or user.updated_grades.exists()
        ):
            user.is_active = False
            user.save(update_fields=["is_active"])
            return Response(
                {
                    "message": "Tài khoản gắn với giảng viên đã có phân công môn học hoặc lịch sử điểm, hệ thống đã chuyển sang trạng thái khóa thay vì xóa.",
                    "archived": True,
                }
            )
        if user.updated_grades.exists() or user.locked_subjects.exists():
            user.is_active = False
            user.save(update_fields=["is_active"])
            return Response(
                {
                    "message": "Tài khoản đã có lịch sử chấm/khóa bảng điểm, hệ thống đã chuyển sang trạng thái khóa để giữ nhật ký dữ liệu.",
                    "archived": True,
                }
            )
        had_profile = hasattr(user, "student_profile") or hasattr(user, "lecturer_profile")
        user.delete()
        msg = (
            "Đã xóa tài khoản (hồ sơ liên kết được giữ lại ở trạng thái chưa gắn tài khoản)."
            if had_profile
            else "Đã xóa tài khoản."
        )
        return Response({"message": msg, "archived": False})


class AccountToggleStatusAPIView(APIView):
    """POST /api/v1/accounts/<id>/toggle-status/"""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.id == request.user.id:
            return Response(
                {"detail": "Không thể tự khóa tài khoản đang đăng nhập."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        state_text = "kích hoạt" if user.is_active else "khóa"
        return Response(
            {
                "message": f"Đã {state_text} tài khoản {user.username}.",
                "account": UserSerializer(user).data,
            }
        )


class AccountResetPasswordAPIView(APIView):
    """POST /api/v1/accounts/<id>/reset-password/"""

    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return Response({"message": f"Đã đặt lại mật khẩu cho tài khoản {user.username}."})
