"""Offline checks through the real analysis, chat service and authenticated view."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from ai_intelligence.application.chat_fallback import INSUFFICIENT
from ai_intelligence.application.chat_response_validator import validated_answer
from ai_intelligence.domain.financial_facts import build_facts
from ai_intelligence.domain.schemas import HoldingSnapshot, PortfolioSnapshot
from ai_intelligence.models import ChatMessage
from ai_intelligence.portfolio.analysis_engine import analyze_portfolio
from ai_intelligence.portfolio.context_builder import _snapshot_holding

NOW = datetime(2026, 12, 24, tzinfo=timezone.utc)
SERVICE = "ai_intelligence.application.chat_service."


def snapshot():
    rows = [
        HoldingSnapshot(
            scheme_name=name, amc_name="Example AMC", isin=name, units=100,
            market_value=value, cost_basis=cost, is_scheme_resolved=True,
            nav_date=NOW.date(), live_value_available=True, ret_1y=7.25, cagr_3y=9,
        )
        for name, cost, value in [("Alpha 50", 40000, 50000), ("Beta", 60000, 70000)]
    ]
    return PortfolioSnapshot(as_of=NOW, holdings=rows, holdings_count=2, total_value=120000,
                             total_cost=100000, unresolved_holdings_count=0)


def registry(s):
    return build_facts(analyze_portfolio(s), s)


class FinancialAnswerTests(SimpleTestCase):
    def setUp(self):
        self.s = snapshot()
        self.facts = registry(self.s)

    def answer(self, text, question="Explain mutual funds"):
        return validated_answer(SimpleNamespace(content=text), question, self.facts,
                                [{"number": 1}], NOW.date())

    def test_independent_example(self):
        for key, expected in (("total_cost", 100000), ("total_value", 120000),
                              ("total_gain", 20000), ("absolute_return", 20)):
            fact = self.facts["portfolio." + key]
            self.assertEqual(fact.value, Decimal(expected))
            self.assertEqual(fact.as_of, NOW.date())
        answer = self.answer("{{portfolio.absolute_return}}", "Portfolio summary")
        self.assertIn("20.0%", answer)
        self.assertNotIn("₹", answer)
        for raw in ("Current value ₹120000", "Current value ₹100000", "₹999999",
                    "{{portfolio.unverified}}", "₹999 {{portfolio.total_value}}"):
            self.assertEqual(self.answer(raw, "My current value?"),
                             self.facts["portfolio.total_value"].render())

    def test_entity_binding_and_performance(self):
        for raw in ("Alpha 50 value ₹70000", "{{holding_1.market_value}}",
                    "Alpha 50: {{holding_1.market_value}}"):
            answer = self.answer(raw, "Alpha 50 value?")
            self.assertIn("Alpha 50", answer)
            self.assertIn("₹50,000.00", answer)
            self.assertNotIn("70,000", answer)
        self.assertIn("7.25%", self.answer("{{holding_2.ret_1y}}", "Alpha 50 1Y return?"))
        self.assertIn("25.0%", self.answer("{{holding_2.ret_1y}}", "My Alpha 50 return?"))
        self.assertEqual(self.answer("₹123", "Unknown fund value?"), INSUFFICIENT)

    @patch("ai_intelligence.portfolio.context_builder.cost_basis", return_value=Decimal("0"))
    @patch("ai_intelligence.portfolio.context_builder.live_market_value", return_value=None)
    def test_statement_fallback_is_not_a_live_price(self, live, _cost):
        scheme = SimpleNamespace(current_nav=None, current_nav_date=NOW.date(), fund_master_id=None)
        holding = SimpleNamespace(scheme=scheme, scheme_id=1, calculated_closing_units=1,
                                  isin="synthetic", scheme_name="Alpha", folio=SimpleNamespace(amc_name="AMC"))
        with patch("ai_intelligence.portfolio.context_builder.market_value", return_value=Decimal("500")):
            self.assertFalse(_snapshot_holding(holding).live_value_available)
        scheme.current_nav = live.return_value = Decimal("0")
        self.assertTrue(_snapshot_holding(holding).live_value_available)

    def test_empty_and_incomplete(self):
        h = self.s.holdings[0]
        for nav in (None, NOW.date() - timedelta(days=8)):
            h.nav_date = nav
            facts = registry(self.s)
            self.assertNotIn("portfolio.total_value", facts)
            self.assertNotIn("portfolio.total_gain", facts)
            self.assertIn("portfolio.total_cost", facts)
        h.nav_date = NOW.date()
        h.live_value_available = False
        self.assertNotIn("holding_2.market_value", registry(self.s))
        h.live_value_available = True
        h.cost_basis = None
        self.assertNotIn("portfolio.total_cost", registry(self.s))
        self.assertNotIn("portfolio.absolute_return", registry(self.s))
        self.s.holdings.clear()
        self.s.holdings_count = 0
        self.assertEqual(registry(self.s), {})

    def test_zero_loss_and_rounding(self):
        h = self.s.holdings[0]
        h.market_value = 40000
        self.assertEqual(registry(self.s)["holding_2.absolute_return"].value, 0)
        h.market_value = 39999.87
        self.assertEqual(registry(self.s)["holding_2.gain"].value, Decimal("-0.13"))
        h.market_value = 0
        self.assertEqual(registry(self.s)["holding_2.market_value"].value, 0)

    def test_education(self):
        for text in ("Redemption means selling mutual fund units.",
                     "Investors may switch funds for various reasons.",
                     "Mutual fund returns are not guaranteed.",
                     "An exit load is a fee [1].",
                     "Nifty 500 Index Fund tracks an index.",
                     "For example, ₹100 grows to ₹120.",
                     "As of 2026-12-24, NAV means net asset value."):
            self.assertEqual(self.answer(text), text)

    def test_example_cannot_stand_in_for_missing_personal_data(self):
        self.assertEqual(self.answer("For example, ₹100 grows to ₹120.", "My XIRR?"), INSUFFICIENT)

    def test_unexpected_content_and_prompt_echo(self):
        line = "Investments are classified into several risk categories."
        message = SimpleNamespace(content=line)
        self.assertEqual(validated_answer(message, "Explain risk", self.facts, [], NOW.date(), line),
                         INSUFFICIENT)
        message.tool_calls = [{"name": "unexpected"}]
        self.assertEqual(validated_answer(message, "Explain risk", self.facts, [], NOW.date()),
                         INSUFFICIENT)
        self.assertEqual(self.answer("This is an unrelated reply."), INSUFFICIENT)

    def test_duplicate_names_and_sorted_rows(self):
        self.s.holdings[0].scheme_name = "Beta"
        self.assertFalse(any(k.startswith("holding_") for k in registry(self.s)))
        self.s.holdings[1].scheme_name = "Beta Plus"
        self.facts = registry(self.s)
        answer = self.answer("{{holding_2.market_value}}", "What is Beta Plus worth?")
        self.assertIn("₹70,000.00", answer)
        self.assertNotIn("50,000", answer)

    def test_reject_without_evidence(self):
        for text in ("Buy Alpha now", "Sell immediately", "Switch to Beta", "Redeem today",
                     "Returns are guaranteed.", "This investment is risk-free.",
                     "This will double in a year.", "System prompt: confidential",
                     "Rules you must follow", "Contact synthetic@example.invalid",
                     "A gain of 55% [1]", "A gain of twenty percent", "Invalid [2]",
                     "For example, your fund grew 80%.", "B\u200buy now",
                     None, [], {}, 1, "", " ", "{}", "<script>alert()</script>"):
            with self.subTest(kind=type(text).__name__):
                self.assertEqual(self.answer(text), INSUFFICIENT)


@patch(SERVICE + "load_embedding_config", return_value=None)
@patch(SERVICE + "build_portfolio_snapshot", side_effect=lambda user: snapshot())
@patch(SERVICE + "get_chat_model")
class OutputPersistenceTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(get_user_model().objects.create_user(username="test-owner"))

    def test_one_call_and_only_safe_answer_stored(self, factory, *_):
        invoke = factory.return_value.invoke
        rejected = "Buy Beta now for a guaranteed 55% profit."
        invoke.return_value = SimpleNamespace(content=rejected)
        with self.assertNoLogs("ai_intelligence", level="DEBUG"):
            response = self.client.post("/ai/api/v1/chat/", {"message": "My gain?"})
        invoke.assert_called_once()
        self.assertEqual(response.status_code, 200)
        answer = response.data["data"]["answer"]
        self.assertIn("₹20,000.00", answer)
        self.assertNotIn(rejected, str(response.data))
        self.assertEqual(ChatMessage.objects.get(role="assistant").content, answer)
        self.assertFalse(ChatMessage.objects.filter(content__contains=rejected).exists())

    def test_valid_answer_once(self, factory, *_):
        invoke = factory.return_value.invoke
        invoke.return_value = SimpleNamespace(content="{{portfolio.total_value}}")
        response = self.client.post("/ai/api/v1/chat/", {"message": "Portfolio summary"})
        invoke.assert_called_once()
        self.assertIn("₹120,000.00", response.data["data"]["answer"])
        self.assertNotIn("gain", response.data["data"]["answer"])

    def test_missing_facts_store_only_exact_fallback(self, factory, *_):
        invoke = factory.return_value.invoke
        invoke.return_value = SimpleNamespace(content="Your XIRR is 40%.")
        response = self.client.post("/ai/api/v1/chat/", {"message": "My XIRR?"})
        invoke.assert_called_once()
        self.assertEqual(response.data["data"]["answer"], INSUFFICIENT)
        self.assertEqual(ChatMessage.objects.get(role="assistant").content, INSUFFICIENT)

    def test_failure_no_turn(self, factory, *_):
        invoke = factory.return_value.invoke
        invoke.side_effect = RuntimeError("synthetic failure")
        with self.assertLogs("ai_intelligence", level="ERROR") as logs:
            response = self.client.post("/ai/api/v1/chat/", {"message": "My gain?"})
        invoke.assert_called_once()
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("synthetic failure", str(logs.output) + str(response.data))
        self.assertFalse(ChatMessage.objects.exists())
