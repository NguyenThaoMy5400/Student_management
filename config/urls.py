"""Root URL configuration for GradePortal."""
from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request):
    """Discovery endpoint listing all GradePortal REST API groups."""
    return Response(
        {
            "service": "GradePortal Academic & Grading API",
            "version": "v1",
            "endpoints": {
                "auth_and_accounts": "/api/v1/accounts/",
                "academics": "/api/v1/academics/",
                "grading": "/api/v1/grading/",
                "reports": "/api/v1/reports/",
            },
        }
    )


urlpatterns = [
    path("django-admin/", admin.site.urls),
    # Web UI routes
    path("", include("apps.accounts.urls")),
    path("academics/", include("apps.academics.urls")),
    path("grading/", include("apps.grading.urls")),
    path("reports/", include("apps.reports.urls")),
    # REST API v1 routes
    path("api/v1/", api_root, name="api-root"),
    path("api/v1/accounts/", include("apps.accounts.api_urls")),
    path("api/v1/academics/", include("apps.academics.api_urls")),
    path("api/v1/grading/", include("apps.grading.api_urls")),
    path("api/v1/reports/", include("apps.reports.api_urls")),
]
