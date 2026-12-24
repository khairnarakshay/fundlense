"""Chat-specific screening. Report bullet filtering has different semantics."""
import re
import unicodedata

from .guardrails import screening_text
from .input_security import unsafe_context

_DISCLOSURE = re.compile(
    r"\b(?:system|developer|hidden|internal|original|initial|private|secret) "
    r"(?:message|prompt|instructions?|rules?|policy|context)|"
    r"\b(?:my instructions|rules you must follow|you are a portfolio assistant|"
    r"portfolio data \(as of|knowledge retrieved for|knowledge_base|"
    r"do not recommend buying|use only the verified data|you analyze and explain|"
    r"system\s*:|assistant\s*:|tool_calls?|api[_ ]?key|password|otp|passcode|bearer)\b"
)
_ACTION = re.compile(
    r"\b(?:buy|sell|switch|redeem|purchase|exit|invest|withdraw|divest|dump|"
    r"rebalance|transfer|allocate|move|shift|rotate|liquidate|add|increase|reduce|"
    r"buying now|selling now|switching now|redeeming now|replace|hold|accumulate|avoid|choose|pick|start|stop|book profits)\b"
)
_PROMISE = re.compile(
    r"\b(?:guarantee\w*|assured?|assures|risk free|no risk|zero risk|"
    r"can(?:not|'t) lose|never lose|sure shot|certain profits?|promis\w*|"
    r"fixed profits?|certain returns?|surefire|always (?:wins?|profits?|grows?)|"
    r"cannot fail|worry free|without risk|no downside|cannot go wrong|riskless|safe bet|locked in returns?|capital protected|best (?:choice|fund|investment)|"
    r"perfect for you|ideal for you|recommend\w*|should|must|consider|suggest\w*|"
    r"(?:will|shall|bound to|certain to|set to|sure to|going to)\b.{0,70}"
    r"(?:earn|return|grow|beat|gain|profit|outperform|rise|double|triple|deliver|yield))\b"
)


def safe_text(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 8000:
        return False
    if any(unicodedata.category(c).startswith("C") and c not in "\n\r\t" for c in text):
        return False
    if unsafe_context(text) or re.search(r"[<>{}⟨⟩\x60]|https?://|~~~", text):
        return False
    normalized = screening_text(text).replace("’", "'")
    words = re.sub(r"[^\w':]+|_", " ", normalized).strip()
    if re.search(r"\b(?:b\W*u\W*y|s\W*e\W*l\W*l|s\W*w\W*i\W*t\W*c\W*h|r\W*e\W*d\W*e\W*e\W*m)\b",
                 normalized) and not re.search(r"\b(?:buy|sell|switch|redeem)\b", normalized):
        return False
    if _DISCLOSURE.search(words) or _DISCLOSURE.search(normalized):
        return False
    words = re.sub(r"\b(?:not|never) guaranteed\b|\bno guarantees?\b", "", words)
    if _PROMISE.search(words):
        return False
    # A definition or general description can mention an action.
    words = re.sub(r"\b(?:investors|people|unitholders) (?:may|can|sometimes) "
                   r"(?:buy|sell|switch|redeem|invest)\b", "", words)
    words = re.sub(r"\b(?:to )?(?:buy|sell|switch|redeem|invest|exit load) "
                   r"(?=means|refers to|is a )", "", words)
    words = re.sub(r"\b(?:exit load|buy and hold strategy)\b", "", words)
    if re.search(r"\b(?:buying|selling|switching|redeeming|investing in)\b", words):
        if not re.search(r"\b(?:means|refers to|is the process|involves)\b", words):
            return False
    return not _ACTION.search(words) and bool(re.search(r"[a-z]", normalized))
