from django.contrib import admin
from django.urls import include, path

from accounts import views as acc

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', acc.home, name='home'),
    path('catalog/', include('catalog.urls')),
    path('scores/', include('scores.urls')),
]
