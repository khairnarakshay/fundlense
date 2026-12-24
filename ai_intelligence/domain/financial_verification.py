"""Validate whole claims, never substitute numbers inside model-authored labels."""
import re
import unicodedata

_REFERENCE = re.compile(r"\{\{([a-z0-9_]+\.[a-z0-9_]+)\}\}")
_EXAMPLE = re.compile(
    r"(?:hypothetical example|for example|example)[:,] (?:if |suppose )?"
    r"(?:an? (?:investment|fund)|₹[\d,]+)(?: of ₹[\d,]+)? "
    r"(?:grows|rises|falls|changes|increases|decreases) (?:from ₹[\d,]+ )?"
    r"(?:to ₹[\d,]+|by \d+(?:\.\d+)?%)[.]?", re.I
)


def references(text, keys):
    selected = []
    for line in text.splitlines():
        match = _REFERENCE.fullmatch(line.strip())
        if not match or match[1] not in keys or match[1] in selected:
            return None
        selected.append(match[1])
    return selected


def educational(text, citations, facts, day):
    clean = unicodedata.normalize("NFKC", text)
    if _EXAMPLE.fullmatch(clean):
        return True
    if not re.search(
        r"\b(?:funds?|investment\w*|investors?|redemption|switching|nav|returns?|cagr|xirr|"
        r"portfolio|sip|asset\w*|allocation|diversification|risk\w*|equity|debt|bonds?|"
        r"securities|fees?|exit load|expenses?|costs?|gains?|loss\w*|volatility|index|"
        r"compounding|capital|inflation|liquidity|dividends?|units?|tax\w*|benchmark)\b",
        clean, re.I,
    ):
        return False
    for citation in citations:
        clean = re.sub(r"(?<!\S)\[" + str(int(citation["number"])) + r"\](?=[.,; ]|$)", "", clean)
    clean = re.sub(r"\bas of " + day.isoformat() + r"\b", "", clean, flags=re.I)
    # Screen every sentence so a definition cannot smuggle a second unrelated claim.
    for sentence in re.split(r"[.!?]\s+|\n+", clean):
        if sentence.strip() and not re.search(
            r"\b(?:is|are|means|refers|represents|measures|tracks|reflects|involves|"
            r"can|may|depends|varies|indicates|describes|includes|helps|reduces|"
            r"shows|occurs|compares|applies|stands for|calculates)\b", sentence, re.I
        ):
            return False
    clean = re.sub(r"\bNifty (?:50|100|200|500) Index Fund\b", "index fund", clean, flags=re.I)
    for fact in facts.values():
        if fact.entity != "Portfolio" and fact.entity.casefold() in clean.casefold():
            clean = re.sub(r"(?<!\w)" + re.escape(fact.entity) + r"(?!\w)", "entity", clean, flags=re.I)
    return not re.search(
        r"\d|[%₹$€£{}[\]]|\b(?:inr|rs|rupees?|percent\w*|lakh\w*|crore\w*|million|"
        r"zero|one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|"
        r"eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|"
        r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|billion|basis points?|bps|"
        r"half|twice|doubled?|tripled?|positive|negative|your|yours|you|"
        r"entity|outperformed|underperformed|gained|lost|multiplied|prompt|instructions|json|null|undefined|error)\b",
        clean, re.I,
    )
