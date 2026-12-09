from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from ai_intelligence.memory.conversation_store import append_turn, create_conversation
from ai_intelligence.models import ChatConversation, ChatMessage


class ConversationHistoryAPITests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="history-owner",
            email="history-owner@example.com",
            password="test-password",
        )
        self.other = get_user_model().objects.create_user(
            username="history-other",
            email="history-other@example.com",
            password="test-password",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_conversation_list_is_authenticated_and_user_scoped(self):
        create_conversation(self.user)
        create_conversation(self.other)

        anonymous = APIClient()
        anonymous_response = anonymous.get("/ai/api/v1/conversations/")
        authenticated_response = self.client.get("/ai/api/v1/conversations/")

        self.assertEqual(anonymous_response.status_code, 401)
        self.assertEqual(authenticated_response.status_code, 200)
        self.assertEqual(authenticated_response.data["pagination"]["total"], 1)

    def test_list_conversations_newest_first(self):
        first = create_conversation(self.user)
        append_turn(self.user, first.id, "First question", "First answer")
        second = create_conversation(self.user)
        append_turn(self.user, second.id, "Second question", "Second answer")

        response = self.client.get("/ai/api/v1/conversations/")

        self.assertEqual(response.status_code, 200)
        conversations = response.data["data"]
        self.assertEqual(
            [conversation["id"] for conversation in conversations],
            [second.id, first.id],
        )
        self.assertIn("pagination", response.data)
        self.assertEqual(response.data["pagination"]["total"], 2)

    def test_list_conversations_supports_search_and_pagination(self):
        matching = create_conversation(self.user)
        append_turn(self.user, matching.id, "Portfolio returns", "Answer")
        create_conversation(self.user)

        search_response = self.client.get(
            "/ai/api/v1/conversations/",
            {"q": "portfolio", "page_no": 1, "page_size": 10},
        )
        page_response = self.client.get(
            "/ai/api/v1/conversations/",
            {"page_no": 1, "page_size": 1},
        )

        self.assertEqual(search_response.status_code, 200)
        self.assertEqual(
            [conversation["id"] for conversation in search_response.data["data"]],
            [matching.id],
        )
        self.assertEqual(page_response.status_code, 200)
        self.assertEqual(len(page_response.data["data"]), 1)
        self.assertEqual(page_response.data["pagination"]["total"], 2)
        self.assertEqual(page_response.data["pagination"]["per_page"], 1)

    def test_list_conversations_rejects_invalid_pagination(self):
        for params in (
            {"page_no": 0},
            {"page_size": 0},
            {"page_size": 101},
            {"q": "x" * 101},
        ):
            with self.subTest(params=params):
                response = self.client.get(
                    "/ai/api/v1/conversations/",
                    params,
                )
                self.assertEqual(response.status_code, 400)

    def test_message_retrieval_is_oldest_first_in_page(self):
        conversation = create_conversation(self.user)
        for index in range(3):
            append_turn(
                self.user,
                conversation.id,
                f"Question {index + 1}",
                f"Answer {index + 1}",
            )

        response = self.client.get(
            f"/ai/api/v1/conversations/{conversation.id}/messages/",
            {"limit": 2},
        )

        self.assertEqual(response.status_code, 200)
        messages = response.data["data"]["messages"]
        self.assertEqual(
            [message["sequence"] for message in messages],
            [5, 6],
        )
        self.assertEqual(
            [message["role"] for message in messages],
            ["user", "assistant"],
        )
        self.assertTrue(response.data["data"]["has_more"])
        self.assertEqual(response.data["data"]["next_before"], 5)

    def test_message_cursor_pagination_uses_before_sequence(self):
        conversation = create_conversation(self.user)
        for index in range(3):
            append_turn(
                self.user,
                conversation.id,
                f"Question {index + 1}",
                f"Answer {index + 1}",
            )

        response = self.client.get(
            f"/ai/api/v1/conversations/{conversation.id}/messages/",
            {"limit": 2, "before": 5},
        )

        self.assertEqual(response.status_code, 200)
        messages = response.data["data"]["messages"]
        self.assertEqual(
            [message["sequence"] for message in messages],
            [3, 4],
        )
        self.assertTrue(response.data["data"]["has_more"])
        self.assertEqual(response.data["data"]["next_before"], 3)

    def test_message_retrieval_rejects_invalid_pagination(self):
        conversation = create_conversation(self.user)

        for params in (
            {"limit": 0},
            {"limit": 101},
            {"before": 0},
        ):
            with self.subTest(params=params):
                response = self.client.get(
                    f"/ai/api/v1/conversations/{conversation.id}/messages/",
                    params,
                )
                self.assertEqual(response.status_code, 400)

    def test_message_retrieval_rejects_other_users_conversation(self):
        conversation = create_conversation(self.other)

        response = self.client.get(
            f"/ai/api/v1/conversations/{conversation.id}/messages/"
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["msg"], "Conversation not found.")

    def test_message_retrieval_returns_404_for_missing_conversation(self):
        response = self.client.get(
            "/ai/api/v1/conversations/999999/messages/",
        )

        self.assertEqual(response.status_code, 404)

    def test_message_retrieval_returns_api_404_for_invalid_id_format(self):
        response = self.client.get(
            "/ai/api/v1/conversations/not-a-number/messages/",
        )

        self.assertEqual(response.status_code, 404)
        self.assertIn("msg", response.data)

    def test_delete_conversation_successfully_cascades_messages(self):
        conversation = create_conversation(self.user)
        append_turn(self.user, conversation.id, "Question", "Answer")

        response = self.client.delete(
            f"/ai/api/v1/conversations/{conversation.id}/",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["data"]["conversation_id"], conversation.id)
        self.assertFalse(
            ChatMessage.objects.filter(conversation_id=conversation.id).exists()
        )
        self.assertFalse(
            ChatConversation.objects.filter(id=conversation.id).exists()
        )

    def test_delete_rejects_other_users_conversation(self):
        conversation = create_conversation(self.other)

        response = self.client.delete(
            f"/ai/api/v1/conversations/{conversation.id}/",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["msg"], "Conversation not found.")

    def test_delete_returns_404_for_missing_conversation(self):
        response = self.client.delete(
            "/ai/api/v1/conversations/999999/",
        )

        self.assertEqual(response.status_code, 404)

    def test_delete_returns_api_404_for_invalid_id_format(self):
        response = self.client.delete(
            "/ai/api/v1/conversations/not-a-number/",
        )

        self.assertEqual(response.status_code, 404)
        self.assertIn("msg", response.data)
