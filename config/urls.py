
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # Kết nối URL của ứng dụng core
    path('', include('core.urls')),
]
