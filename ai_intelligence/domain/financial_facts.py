"""Request-local, displayable facts. Never derive returns from model text."""
from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ai_intelligence.portfolio.analysis_engine import STALE_NAV_DAYS
from .chat_guardrails import safe_text
from .schemas import PortfolioAnalysisResult, PortfolioSnapshot


@dataclass(frozen=True)
class Fact:
    entity: str
    metric: str
    label: str
    value: Decimal
    unit: str
    as_of: date

    def render(self):
        if self.unit == "INR":
            number = f"₹{self.value:,.2f}"
        else:
            number = f"{self.value:f}{self.unit}"
        return f"{self.entity} — {self.label}: {number} (as of {self.as_of})."


def build_facts(analysis: PortfolioAnalysisResult, snapshot: PortfolioSnapshot) -> dict[str, Fact]:
    a = analysis
    day = a.as_of.date()
    facts = {}

    def add(key, entity, label, value, unit="%", when=day):
        if value is None or not safe_text(entity) or any(c in entity for c in "\r\n{}<>"):
            return
        number = Decimal(str(value))
        if number.is_finite():
            facts[key] = Fact(entity, key.split(".")[-1], label, number, unit, when)

    if not a.holdings_count:
        return facts
    add("portfolio.count", "Portfolio", "holdings", a.holdings_count, "")
    # Match the engine's stable sort on rounded market values, including ties.
    rows = []
    sources = []
    complete = costs = True
    if isinstance(snapshot, PortfolioSnapshot):
        sources = sorted(snapshot.holdings, key=lambda h: round(h.market_value, 2), reverse=True)
        if len(sources) != a.holdings_count or len(a.holdings) != len(sources):
            return facts
        for h, source in zip(a.holdings, sources):
            if (source.isin, source.scheme_name) != (h.isin, h.scheme_name):
                return facts
            nav = source.nav_date
            priced = (source.is_scheme_resolved and source.live_value_available is True
                      and type(nav) is date and 0 <= (day - nav).days <= STALE_NAV_DAYS)
            complete &= priced
            costs &= source.cost_basis is not None
            rows.append((h, priced, nav))
    elif a.holdings or a.warnings or a.holdings_count < 1:
        return facts

    if costs:
        add("portfolio.total_cost", "Portfolio", "invested amount", a.total_cost, "INR")
    if complete:
        add("portfolio.total_value", "Portfolio", "current value", a.total_value, "INR")
        if costs:
            add("portfolio.total_gain", "Portfolio", "investor gain", a.total_gain, "INR")
            add("portfolio.absolute_return", "Portfolio", "investor absolute return", a.total_gain_percent)
        c = a.concentration
        for kind, name, pct in (("holding", c.top_holding_name, c.top_holding_percent),
                                ("amc", c.top_amc_name, c.top_amc_percent)):
            if name and (kind != "holding" or sum(h.scheme_name == name for h in a.holdings) <= 1):
                add(f"portfolio.top_{kind}", name, f"largest {kind.upper()} weight" if kind == "amc"
                    else "largest holding weight", pct)
        add("portfolio.hhi", "Portfolio", "concentration index (HHI)", c.herfindahl_index, "")
        for kind, items in (("asset", a.allocation_by_asset_type), ("amc", a.allocation_by_amc)):
            for i, item in enumerate(items, 1):
                add(f"{kind}_{i}.allocation", item.label, f"{kind} allocation", item.percent)
        if all(h.expense_ratio is not None for h in a.holdings):
            add("portfolio.expense_ratio", "Portfolio", "weighted expense ratio", a.expense_ratio_weighted)
        if rows and all(s.volatility_1y is not None for s in sources):
            add("portfolio.volatility", "Portfolio", "weighted 1Y volatility proxy",
                a.portfolio_weighted_volatility_1y)

    names = Counter(h.scheme_name.casefold() for h in a.holdings)
    for i, (h, priced, nav) in enumerate(rows, 1):
        name = h.scheme_name
        if names[name.casefold()] != 1:
            continue
        prefix = f"holding_{i}."
        add(prefix+"cost", name, "invested amount", h.cost_basis, "INR")
        if h.is_scheme_resolved:
            add(prefix+"ret_1y", name, "fund performance (1Y return)", h.ret_1y)
            add(prefix+"cagr_3y", name, "fund performance (3Y CAGR)", h.cagr_3y)
            add(prefix+"expense_ratio", name, "fund expense ratio", h.expense_ratio)
        if priced:
            add(prefix+"market_value", name, "current value", h.market_value, "INR", nav)
            add(prefix+"gain", name, "investor gain", h.gain, "INR", nav)
            add(prefix+"absolute_return", name, "investor absolute return", h.gain_percent, "%", nav)
            if complete:
                add(prefix+"weight", name, "portfolio weight", h.weight_percent)
    return facts
