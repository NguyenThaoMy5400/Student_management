from django.urls import path

from . import views as v

urlpatterns = [
    path('entry/', v.ScoreEntry.as_view(), name='score_entry'),
    path('stats/', v.ScoreStats.as_view(), name='score_stats'),
    path('export/', v.ExportExcel.as_view(), name='score_export'),
    path('my/', v.my_scores, name='my_scores'),
]
