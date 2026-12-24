from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render

from .models import User
from .permissions import admin_required


def home_redirect_view(request):
    """Entry route redirecting users based on role."""
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if not request.user.is_active:
        logout(request)
        messages.error(request, "Tài khoản đã bị khóa hoặc chưa được kích hoạt.")
        return redirect("accounts:login")
    if request.user.is_admin_role:
        return redirect("reports:admin_dashboard")
    if request.user.is_lecturer_role:
        return redirect("academics:lecturer_home")
    return redirect("academics:student_home")


def login_view(request):
    """Render login page and handle classic POST fallback alongside API login."""
    if request.user.is_authenticated and request.user.is_active:
        return redirect("accounts:home")

    error_message = None
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        existing = User.objects.filter(username=username).first()
        if existing and not existing.is_active:
            error_message = "Tài khoản đã bị khóa hoặc chưa được kích hoạt. Vui lòng liên hệ Quản trị viên."
        else:
            user = authenticate(request, username=username, password=password)
            if user and user.is_active:
                login(request, user)
                return redirect("accounts:home")
            error_message = "Tên đăng nhập hoặc mật khẩu không chính xác."

    return render(request, "accounts/login.html", {"error_message": error_message})


def logout_view(request):
    """Log out user and return to login screen."""
    logout(request)
    return redirect("accounts:login")


@admin_required
def admin_accounts_view(request):
    """Admin Account & Permission Management UI."""
    from apps.academics.models import LecturerProfile, StudentProfile

    unlinked_students = StudentProfile.objects.filter(user__isnull=True, is_active=True).order_by("student_code")
    unlinked_lecturers = LecturerProfile.objects.filter(user__isnull=True, is_active=True).order_by("lecturer_code")
    return render(
        request,
        "accounts/admin_accounts.html",
        {
            "active_menu": "accounts",
            "unlinked_students": unlinked_students,
            "unlinked_lecturers": unlinked_lecturers,
        },
    )
