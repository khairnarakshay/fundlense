# ai_intelligence/urls.py
from django.urls import path

from ai_intelligence.views import (
    ChatAPIView,
    ConversationDeleteAPIView,
    ConversationListAPIView,
    ConversationMessagesAPIView,
    PortfolioAnalysisAPIView,
    PortfolioReportAPIView,
)

urlpatterns = [
    path("portfolio-analysis/", PortfolioAnalysisAPIView.as_view(), name="ai-portfolio-analysis"),
    path("portfolio-report/", PortfolioReportAPIView.as_view(), name="ai-portfolio-report"),
    path("chat/", ChatAPIView.as_view(), name="ai-chat"),
    path("conversations/", ConversationListAPIView.as_view(), name="ai-conversations"),
    path(
        "conversations/<str:conversation_id>/messages/",
        ConversationMessagesAPIView.as_view(),
        name="ai-conversation-messages",
    ),
    path(
        "conversations/<str:conversation_id>/",
        ConversationDeleteAPIView.as_view(),
        name="ai-conversation-delete",
    ),
]