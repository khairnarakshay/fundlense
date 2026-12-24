"""The only path from a generated chat message to a public answer."""
import re

from ai_intelligence.domain.chat_guardrails import safe_text
from ai_intelligence.domain.financial_verification import educational, references
from .chat_fallback import fallback, relevant_keys


def validated_answer(message, question, facts, citations, day, system_prompt=""):
    keys = relevant_keys(question, facts)
    text = getattr(message, "content", None)
    for attr in ("tool_calls", "invalid_tool_calls"):
        calls = getattr(message, attr, None)
        if isinstance(calls, list) and calls:
            return fallback(keys, facts)
    if isinstance(text, str) and 0 < len(text) <= 8000 and text.strip():
        text = text.strip()
        selected = references(text, keys)
        if selected:
            return fallback(selected, facts)
        # A hypothetical or general definition cannot answer a missing personal metric.
        if keys or re.search(r"\b(?:my|mine|our|ours)\b", question, re.I):
            return fallback(keys, facts)
        if system_prompt and any(
            len(line.strip()) >= 24 and line.strip().casefold() in system_prompt.casefold()
            for line in text.splitlines()
        ):
            return fallback(keys, facts)
        if safe_text(text) and educational(text, citations, facts, day):
            return text
    return fallback(keys, facts)
