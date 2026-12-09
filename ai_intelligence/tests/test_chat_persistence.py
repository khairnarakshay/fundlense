from datetime import datetime, timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from langchain_core.messages import AIMessage, HumanMessage
from rest_framework.test import APIClient

from ai_intelligence.application.chat_service import ask_portfolio_question
from ai_intelligence.domain.schemas import (
    ConcentrationMetrics,
    PortfolioAnalysisResult,
)
from ai_intelligence.memory.conversation_store import append_turn, create_conversation
from ai_intelligence.models import ChatConversation, ChatMessage


class FakeAIMessage:
    def __init__(self, content):
        self.content = content


class FakeChatModel:
    def __init__(self, response_text="Persisted answer"):
        self.response_text = response_text
        self.last_messages = None

    def invoke(self, messages):
        self.last_messages = messages
        return FakeAIMessage(self.response_text)


def make_analysis():
    return PortfolioAnalysisResult(
        as_of=datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc),
        total_value=1000,
        total_cost=800,
        total_gain=200,
        total_gain_percent=25,
        holdings_count=1,
        expense_ratio_weighted=None,
        allocation_by_asset_type=[],
        allocation_by_amc=[],
        concentration=ConcentrationMetrics(),
        portfolio_weighted_volatility_1y=None,
        warnings=[],
        not_computed=[],
    )


class ChatHistoryContextTests(SimpleTestCase):
    @patch("ai_intelligence.application.chat_service.build_portfolio_snapshot")
    @patch("ai_intelligence.application.chat_service.analyze_portfolio")
    def test_conversation_argument_is_available_to_history_builder(
        self,
        mock_analyze,
        mock_snapshot,
    ):
        mock_snapshot.return_value = object()
        mock_analyze.return_value = make_analysis()
        fake = FakeChatModel()
        conversation = object()

        with patch(
            "ai_intelligence.application.chat_service.build_history",
            return_value=type(
                "History",
                (),
                {"messages": [
                    HumanMessage(content="Earlier question"),
                    AIMessage(content="Earlier answer"),
                ]},
            ),
        ) as mock_build_history:
            ask_portfolio_question(
                user=object(),
                question="Current question",
                chat_model=fake,
                conversation=conversation,
            )

        mock_build_history.assert_called_once()
        self.assertEqual(mock_build_history.call_args.args[0], conversation)
        self.assertEqual(fake.last_messages[1].content, "Earlier question")
        self.assertEqual(fake.last_messages[2].content, "Earlier answer")
        self.assertEqual(fake.last_messages[3].content, "Current question")


class ChatPersistenceAPITests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="chat-owner",
            email="chat-owner@example.com",
            password="test-password",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    @patch("ai_intelligence.views.ask_portfolio_question")
    def test_new_chat_creates_conversation_and_persists_turn(self, mock_chat):
        mock_chat.return_value = {
            "answer": "Persisted answer",
            "as_of": "2026-12-09T12:00:00Z",
            "warnings": [],
            "not_computed": [],
        }

        response = self.client.post(
            "/ai/api/v1/chat/",
            {"question": "What is my portfolio allocation?"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        conversation_id = response.data["data"]["conversation_id"]
        conversation = ChatConversation.objects.get(
            id=conversation_id,
            user=self.user,
        )
        messages = list(
            ChatMessage.objects.filter(conversation=conversation).order_by("sequence")
        )

        self.assertEqual(conversation.message_count, 2)
        self.assertEqual(conversation.title, "What is my portfolio allocation?")
        self.assertEqual(
            [(message.role, message.content) for message in messages],
            [
                ("user", "What is my portfolio allocation?"),
                ("assistant", "Persisted answer"),
            ],
        )

    @patch("ai_intelligence.views.ask_portfolio_question")
    def test_existing_owned_conversation_is_continued(self, mock_chat):
        conversation = create_conversation(self.user)
        append_turn(
            self.user,
            conversation.id,
            "First question",
            "First answer",
        )
        mock_chat.return_value = {
            "answer": "Second answer",
            "as_of": "2026-12-09T12:00:00Z",
            "warnings": [],
            "not_computed": [],
        }

        response = self.client.post(
            "/ai/api/v1/chat/",
            {
                "message": "Second question",
                "conversation_id": conversation.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["conversation_id"], conversation.id)
        conversation.refresh_from_db()
        self.assertEqual(conversation.message_count, 4)
        self.assertEqual(
            list(
                ChatMessage.objects.filter(conversation=conversation)
                .order_by("sequence")
                .values_list("role", "content")
            ),
            [
                ("user", "First question"),
                ("assistant", "First answer"),
                ("user", "Second question"),
                ("assistant", "Second answer"),
            ],
        )
        mock_chat.assert_called_once()

        self.assertEqual(
            mock_chat.call_args.kwargs["conversation"].pk,
            conversation.pk
        )

    @patch("ai_intelligence.views.ask_portfolio_question")
    def test_other_users_conversation_is_rejected(self, mock_chat):
        other = get_user_model().objects.create_user(
            username="other-chat-user",
            email="other-chat-user@example.com",
            password="test-password",
        )
        other_conversation = create_conversation(other)

        response = self.client.post(
            "/ai/api/v1/chat/",
            {
                "question": "Private question",
                "conversation_id": other_conversation.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        mock_chat.assert_not_called()

    def test_empty_question_is_validated_by_serializer(self):
        response = self.client.post(
            "/ai/api/v1/chat/",
            {"question": "   "},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(ChatConversation.objects.filter(user=self.user).count(), 0)
