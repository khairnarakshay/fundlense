from django.urls import path

from .views import CASStatementDeleteAPIView, CASStatementListAPIView, CASStatementUploadAPIView

urlpatterns = [
    path("upload/", CASStatementUploadAPIView.as_view(), name="cas-statement-upload"),
    path("statements/", CASStatementListAPIView.as_view(), name="cas-statement-list"),
    path("statements/delete/<int:statement_id>/", CASStatementDeleteAPIView.as_view(), name="cas-statement-delete"),
]
