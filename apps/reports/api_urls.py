from django.urls import path
from . import api_views

app_name = "reports_api"

urlpatterns = [
    path("dashboard/", api_views.DashboardMetricsAPIView.as_view(), name="dashboard"),
    path("summary/", api_views.ReportSummaryAPIView.as_view(), name="summary"),
    path("export/excel/", api_views.ReportExportExcelAPIView.as_view(), name="export_excel"),
    path("export/pdf/", api_views.ReportExportPDFAPIView.as_view(), name="export_pdf"),
    path(
        "lecturer/subjects/<int:subject_id>/stats/",
        api_views.LecturerSubjectStatsAPIView.as_view(),
        name="lecturer_subject_stats",
    ),
    path(
        "lecturer/subjects/<int:subject_id>/export/excel/",
        api_views.LecturerSubjectExportExcelAPIView.as_view(),
        name="lecturer_export_excel",
    ),
    path(
        "lecturer/subjects/<int:subject_id>/export/pdf/",
        api_views.LecturerSubjectExportPDFAPIView.as_view(),
        name="lecturer_export_pdf",
    ),
]
