"""Only the original request and the verified registry may select fallback facts."""
import re

INSUFFICIENT = "I don't have enough verified portfolio information to answer this accurately."

_INTENTS = (
    (r"invested|investments?|cost|principal", ("total_cost", "cost")),
    (r"value|worth|balance|corpus", ("total_value", "market_value")),
    (r"gain|gains|profit|loss|losses", ("total_gain", "gain")),
    (r"returns?|performance", ("absolute_return",)),
    (r"expenses?|ter", ("expense_ratio",)),
    (r"weight|allocation", ("allocation", "weight")),
    (r"concentration|largest", ("top_holding", "top_amc", "hhi")),
    (r"volatility", ("volatility",)),
    (r"how many|count", ("count",)),
)


def relevant_keys(question, facts):
    q = question.casefold()
    names = {f.entity.casefold() for k, f in facts.items() if k.startswith("holding_")}
    entities = set()
    # Prefer the longest complete name. Alpha must not match Alpha Plus.
    for name in sorted(names, key=len, reverse=True):
        if name in q:
            q, matches = re.subn(r"(?<!\w)" + re.escape(name) + r"(?!\w)", " ", q)
            if matches:
                entities.add(name)
    if not entities and re.match(r"(?:what (?:is|are)|explain|define|how (?:do|does))\b", q) and not re.search(
        r"\b(?:my|mine|our|portfolio|fund|scheme)\b", q
    ):
        return []
    if re.search(r"\b(?:xirr|sip|overlap|nav|forecast|future|expected|predict|tax|benchmark)\b", q):
        return []
    if re.search(r"\b(?:fund|scheme|holding)\b", q) and not entities and "largest" not in q:
        return []
    if re.search(r"\b(?:my|investor|personal)\b", q) and re.search(r"\b(?:1|3|one|three)[ -]?y", q):
        return []
    if re.search(r"\b(?:1|one)[ -]?(?:y|year)\b", q):
        metrics = ["ret_1y"]
    elif re.search(r"\b(?:3|three)[ -]?(?:y|years?)\b", q):
        metrics = ["cagr_3y"]
    elif re.search(r"\d|\bcagr\b", q):
        return []
    else:
        metrics = [m for pattern, group in _INTENTS if re.search(r"\b(?:"+pattern+r")\b", q)
                   for m in group]
        if not metrics and re.search(r"\b(?:portfolio|summary|overview|doing)\b", q):
            metrics = ["total_cost", "total_value", "total_gain", "absolute_return"]
    if entities:
        return [k for k, f in facts.items() if k.startswith("holding_")
                and f.entity.casefold() in entities and f.metric in metrics]
    return [k for k, f in facts.items() if not k.startswith("holding_") and f.metric in metrics]


def fallback(keys, facts):
    return "\n".join(facts[k].render() for k in keys[:10]) or INSUFFICIENT
