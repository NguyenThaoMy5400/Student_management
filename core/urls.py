
from django.urls import path
from django.views.generic import RedirectView
from . import views

urlpatterns = [
    # Trang chủ tự chuyển đến trang đăng nhập
    path('', RedirectView.as_view(
        pattern_name='login',
        permanent=False
    ), name='home'),

    # Trang đăng nhập
    path('login/', views.login_page, name='login'),
]
