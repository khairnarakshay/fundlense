# ai_intelligence/tests/test_chat_service.py
"""
Tests for Phase 4's chat service. Uses a FakeChatModel stub (no real network
call) injected via ask_portfolio_question's chat_model= parameter - anything
with an .invoke(messages) -> object-with-.content method works, matching
LangChain's own BaseChatModel interface by duck typing rather than needing to
subclass it. build_portfolio_snapshot/analyze_portfolio are patched so this
stays fully DB-free - the analysis engine itself is already covered
separately in test_analysis_engine.py.
"""
from datetime import datetime, timezone
from unittest.mock import patch

from django.test import SimpleTestCase

from ai_intelligence.application.chat_service import ChatInputError, ask_portfolio_question
from ai_intelligence.domain.schemas import ConcentrationMetrics, DataCompletenessWarning, PortfolioAnalysisResult
from ai_intelligence.embeddings.factory import EmbeddingConfig

NOW = datetime(2026, 10, 22, tzinfo=timezone.utc)


class _FakeAIMessage:
    def __init__(self, content):
        self.content = content


class FakeChatModel:
    """Records the messages it was called with, so tests can inspect exactly
    what grounding context reached the 'model'."""

    def __init__(self, response_text="This is a fake answer."):
        self.response_text = response_text
        self.last_messages = None

    def invoke(self, messages):
        self.last_messages = messages
        return _FakeAIMessage(self.response_text)


def _full_analysis() -> PortfolioAnalysisResult:
    return PortfolioAnalysisResult(
        as_of=NOW, total_value=11000.0, total_cost=10000.0, total_gain=1000.0,
        total_gain_percent=10.0, holdings_count=2, expense_ratio_weighted=1.1,
        allocation_by_asset_type=[], allocation_by_amc=[],
        concentration=ConcentrationMetrics(top_holding_name="Fund A", top_holding_percent=60.0,
                                           top_amc_name="AMC X", top_amc_percent=60.0,
                                           herfindahl_index=5000.0, herfindahl_label="high concentration"),
        portfolio_weighted_volatility_1y=14.0,
        warnings=[], not_computed=["xirr", "sip_summary", "portfolio_overlap"],
    )


def _empty_analysis() -> PortfolioAnalysisResult:
    return PortfolioAnalysisResult(
        as_of=NOW, total_value=0.0, total_cost=0.0, total_gain=0.0, total_gain_percent=None,
        holdings_count=0, expense_ratio_weighted=None, allocation_by_asset_type=[],
        allocation_by_amc=[], concentration=ConcentrationMetrics(),
        portfolio_weighted_volatility_1y=None,
        warnings=[DataCompletenessWarning(code="no_holdings", message="No current holdings found for this user.")],
        not_computed=["xirr", "sip_summary", "portfolio_overlap"],
    )


class ChatInputValidationTests(SimpleTestCase):
    def test_empty_question_raises(self):
        with self.assertRaises(ChatInputError):
            ask_portfolio_question(user=object(), question="", chat_model=FakeChatModel())

    def test_whitespace_only_question_raises(self):
        with self.assertRaises(ChatInputError):
            ask_portfolio_question(user=object(), question="   ", chat_model=FakeChatModel())

    def test_too_long_question_raises(self):
        with self.assertRaises(ChatInputError):
            ask_portfolio_question(user=object(), question="x" * 3000, chat_model=FakeChatModel())


class ChatGroundingTests(SimpleTestCase):
    @patch("ai_intelligence.application.chat_service.analyze_portfolio")
    @patch("ai_intelligence.application.chat_service.build_portfolio_snapshot")
    def test_grounding_context_includes_verified_numbers(self, mock_snapshot, mock_analyze):
        mock_snapshot.return_value = object()
        mock_analyze.return_value = _full_analysis()
        fake = FakeChatModel()

        ask_portfolio_question(user=object(), question="What is my portfolio worth?", chat_model=fake)

        system_message = fake.last_messages[0].content
        self.assertIn("11000.0", system_message)       # total_value, verbatim
        self.assertIn("Fund A", system_message)          # top holding, verbatim
        self.assertIn("xirr", system_message)             # not_computed surfaced, so the model knows not to guess

    @patch("ai_intelligence.application.chat_service.analyze_portfolio")
    @patch("ai_intelligence.application.chat_service.build_portfolio_snapshot")
    def test_empty_portfolio_grounds_without_crashing(self, mock_snapshot, mock_analyze):
        mock_snapshot.return_value = object()
        mock_analyze.return_value = _empty_analysis()
        fake = FakeChatModel()

        result = ask_portfolio_question(user=object(), question="How is my portfolio doing?", chat_model=fake)

        self.assertIn("no holdings", fake.last_messages[0].content.lower())
        self.assertEqual(result["answer"], "I don't have enough verified portfolio information to answer this accurately.")

    @patch("ai_intelligence.application.chat_service.analyze_portfolio")
    @patch("ai_intelligence.application.chat_service.build_portfolio_snapshot")
    def test_response_shape(self, mock_snapshot, mock_analyze):
        mock_snapshot.return_value = object()
        mock_analyze.return_value = _full_analysis()
        fake = FakeChatModel(response_text="Your portfolio is worth 11000.")

        result = ask_portfolio_question(user=object(), question="value?", chat_model=fake)

        self.assertIn("₹11,000.00", result["answer"])
        self.assertIn("xirr", result["not_computed"])
        self.assertEqual(result["as_of"], NOW.isoformat())
        self.assertEqual(result["citations"], [])

    @patch("ai_intelligence.application.chat_service.format_knowledge_context")
    @patch("ai_intelligence.application.chat_service.retrieve_knowledge")
    @patch("ai_intelligence.application.chat_service.load_embedding_config")
    @patch("ai_intelligence.application.chat_service.analyze_portfolio")
    @patch("ai_intelligence.application.chat_service.build_portfolio_snapshot")
    def test_rag_context_and_citations_are_added_to_chat(
        self,
        mock_snapshot,
        mock_analyze,
        mock_load_config,
        mock_retrieve,
        mock_format_context,
    ):
        mock_snapshot.return_value = object()
        mock_analyze.return_value = _full_analysis()
        mock_load_config.return_value = EmbeddingConfig(
            provider="fake",
            model_id="hashing-v1",
            dimensions=384,
            api_token=None,
        )
        mock_retrieve.return_value = [object()]
        mock_format_context.return_value = (
            "<knowledge_base>\n[1] Guide (education)\nExit load is a fee.\n</knowledge_base>",
            [{
                "number": 1,
                "title": "Guide",
                "source": "guide.md",
                "doc_type": "education",
                "version": "",
                "chunk_index": 0,
            }],
        )
        fake = FakeChatModel()
        user = object()

        result = ask_portfolio_question(
            user=user,
            question="What is an exit load?",
            chat_model=fake,
        )

        mock_retrieve.assert_called_once_with("What is an exit load?", user=user)
        self.assertIn("Knowledge retrieved for this question", fake.last_messages[0].content)
        self.assertIn("[1] Guide", fake.last_messages[0].content)
        self.assertEqual(result["citations"][0]["source"], "guide.md")