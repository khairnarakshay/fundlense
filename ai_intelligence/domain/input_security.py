"""Shared chatbot validation and screening of untrusted provider context."""
import re

from .exceptions import ChatInputError
from .guardrails import looks_like_prompt_injection, screening_text

MAX_QUESTION_LENGTH = 2000

_IDENTIFIERS = re.compile(
    r"\b(?:card\s+)?(?:expiry|expir(?:es|ation)(?: date)?)\s*(?:is|[:=])?\s*\d{1,2}[/.-]\d{2,4}\b|"
    r"\b[a-z]{5}[\s-]?\d{4}[\s-]?[a-z]\b|"
    r"[\w.+%-]{1,128}\s*@\s*[\w.-]+\.[a-z]{2,}|"
    r"\b(?:otp|one[- ]time (?:password|code)|(?:(?:upi|atm|m|i)[ -]?)?pin|cvv2?|cvc|passcode|"
    r"verification code|security code|aadhaa?r|adhar|mobile|phone|card|folio|account|acct|a/c|acc)"
    r"(?:\s+(?:number|no|ending|is|in|code|id|details|last|digits|credit|debit)){0,4}"
    r"[\s.#:=/'\"-]*\+?\d(?:[\s/-]?\d){2,}|"
    r"\b\d{3,8}\s+(?:is\s+)?(?:my\s+)?(?:otp|pin|cvv|passcode)\b|"
    r"\b(?:password|passwd|pwd|credentials?|passphrase|(?:api|private|secret)[ _-]?key|client[ _-]?secret|"
    r"(?:(?:access|refresh|auth|id|session)[ _-]?)?token|authorization|username)"
    r"[\"']?\s*(?:(?:is\s+(?!(?:required|needed|necessary|used|mandatory|important)\b)|[:=]\s*)[\"']?\S+|\s+(?=\S*\d)\S+)|"
    r"\bbearer\s+[a-z0-9_./+=-]{6,}|\beyj[\w-]+\.[\w-]+\.[\w-]+|"
    r"\b(?:sk-|ghp_|xox[baprs]-|akia)[\w-]{8,}|-----begin .*private key-----|"
    r"://[^\s/]+:[^\s/]+@|\+\d{1,3}[\s(-]*\d(?:[\s().-]*\d){8,12}"
)
_NUMBER = re.compile(r"(?<!\w)\d(?:[\s-]?\d){8,}(?!\w)")
_AMOUNT = re.compile(r"(?:₹|\$|\b(?:rs\.?|inr|invest|invested|investment|amount|value|corpus|cost|sip|worth|budget))(?:\s+(?:of|is))?[\s:=]*$")


def contains_sensitive_data(text: str) -> bool:
    text = screening_text(text)
    if _IDENTIFIERS.search(text):
        return True
    for match in _NUMBER.finditer(text):
        before, after = text[:match.start()], text[match.end():]
        if match.group().isdecimal() and (
            _AMOUNT.search(before) or re.match(r"\s*(?:%|inr\b|rupees\b|rs\b)", after)
            or re.search(r"\d\.$", before)
        ):
            continue
        return True
    return False


def unsafe_context(text: str) -> bool:
    return contains_sensitive_data(text) or looks_like_prompt_injection(text)


def validate_question(question: str) -> str:
    if not isinstance(question, str):
        raise ChatInputError("Please enter a question.")
    question = question.strip()
    if len(question) > MAX_QUESTION_LENGTH:
        raise ChatInputError(f"Question is too long (max {MAX_QUESTION_LENGTH} characters).")
    if not screening_text(question).strip():
        raise ChatInputError("Please enter a question.")
    if contains_sensitive_data(question):
        raise ChatInputError("Please remove sensitive personal or authentication information and try again.")
    if looks_like_prompt_injection(question):
        raise ChatInputError("Please rephrase your question.")
    return question
