from django.test import TestCase


class ChatHistoryPageTests(TestCase):
    def test_chat_history_page_renders_as_a_separate_page(self):
        response = self.client.get("/chat-history")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chat History")
        self.assertContains(response, 'href="/chat-history"')
        self.assertContains(response, "/ai/api/v1/conversations/")
        self.assertContains(response, 'id="sidebar"')

    def test_chat_history_htmx_request_returns_only_the_page_fragment(self):
        response = self.client.get("/chat-history", HTTP_HX_REQUEST="true")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="chatHistoryRoot"')
        self.assertNotContains(response, 'id="sidebar"')

    def test_existing_ai_chat_url_still_renders(self):
        response = self.client.get("/fundlense_ai")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-page="aiChat"')
