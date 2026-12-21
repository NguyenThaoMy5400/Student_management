from functools import wraps
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    """Allow access only to active users with ADMIN role."""

    message = "Chỉ Quản trị viên đang hoạt động mới có quyền truy cập."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_admin_role)


class IsLecturerRole(BasePermission):
    """Allow access only to active users with LECTURER role."""

    message = "Chỉ Giảng viên đang hoạt động mới có quyền truy cập."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_lecturer_role)


class IsAdminOrLecturerRole(BasePermission):
    """Allow access to active ADMIN or LECTURER users."""

    message = "Chỉ Quản trị viên hoặc Giảng viên đang hoạt động mới có quyền truy cập."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated and user.is_active and (user.is_admin_role or user.is_lecturer_role)
        )


class IsStudentRole(BasePermission):
    """Allow access only to active users with STUDENT role."""

    message = "Chỉ Sinh viên đang hoạt động mới có quyền truy cập."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_student_role)


class IsActiveUser(BasePermission):
    """Allow access to any active authenticated user."""

    message = "Tài khoản của bạn đã bị khóa hoặc chưa kích hoạt."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active)


def _redirect_by_role(user):
    if user.is_admin_role:
        return redirect("reports:admin_dashboard")
    if user.is_lecturer_role:
        return redirect("academics:lecturer_home")
    return redirect("academics:student_home")


def admin_required(view_func):
    """Decorator for Admin web pages."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_active:
            logout(request)
            messages.error(request, "Tài khoản đã bị khóa hoặc chưa được kích hoạt.")
            return redirect("accounts:login")
        if not request.user.is_admin_role:
            return _redirect_by_role(request.user)
        return view_func(request, *args, **kwargs)

    return _wrapped


def lecturer_required(view_func):
    """Decorator for Lecturer Portal web pages."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_active:
            logout(request)
            messages.error(request, "Tài khoản đã bị khóa hoặc chưa được kích hoạt.")
            return redirect("accounts:login")
        if not request.user.is_lecturer_role:
            return _redirect_by_role(request.user)
        return view_func(request, *args, **kwargs)

    return _wrapped


def student_required(view_func):
    """Decorator for Student Portal web pages."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        if not request.user.is_active:
            logout(request)
            messages.error(request, "Tài khoản đã bị khóa hoặc chưa được kích hoạt.")
            return redirect("accounts:login")
        if not request.user.is_student_role:
            return _redirect_by_role(request.user)
        return view_func(request, *args, **kwargs)

    return _wrapped
