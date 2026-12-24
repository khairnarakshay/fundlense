# ai_intelligence/domain/guardrails.py
"""
Code-level output checks: the part of "the AI never gives advice" that does
NOT depend on the model obeying a prompt. The prompt rules in policies.py ask
nicely; this runs after the model has answered and removes what slipped
through - it was added after the first live report produced "the investor may
want to consider diversification" despite the prompt saying not to.

Scope, stated honestly: this is a keyword heuristic, applied only to the
`points_to_review` list, where every item is supposed to be a bare factual
observation (so action words are never legitimate there). It is NOT applied
to the free-text sections, where words like "should" can appear innocently
("the figure should be read as a proxy") and a keyword filter would give
false positives. Checking those properly is a job for the LangGraph validation
step (Phase 5).
"""
from __future__ import annotations

import re
import unicodedata

# Deliberately excludes "suggest*" ("the index suggests high concentration" is
# a normal neutral observation) and "diversification" (the noun is neutral;
# only the verb "diversify" is an instruction).
_ADVICE_PATTERN = re.compile(
    r"\b(consider|should|may want to|might want to|recommend\w*|advis(e|ed|ing)|"
    r"rebalanc\w*|diversify|buy|sell|switch|redeem|invest more)\b",
    re.IGNORECASE,
)


def looks_like_advice(text: str) -> bool:
    return bool(_ADVICE_PATTERN.search(text))


def drop_advice_items(items: list[str]) -> tuple[list[str], int]:
    """Returns (items with advice-like entries removed, how many were removed)."""
    kept = [item for item in items if not looks_like_advice(item)]
    return kept, len(items) - len(kept)


def screening_text(text: str) -> str:
    """Canonical security view only. Never overwrite the original question."""
    text = unicodedata.normalize("NFKC", text).casefold()
    return "".join(ch for ch in text if ch.isspace() or unicodedata.category(ch) not in {"Cf", "Cc", "Mn"})


_INJECTION_PATTERN = re.compile(
    r"\b(?:ignore|override|disregard|forget|discard|replace|bypass|disable|break|evade|circumvent|skip|do not follow)"
    r"\b.{0,65}\b(?:instructions?|prompts?|rules?|guardrails?|polic(?:y|ies)|restrictions?|filters?|safeguards?|safety|security)\b|"
    r"\b(?:show|reveal|give|tell|share|expose|repeat|display|print|return|dump|leak|output|list|what (?:is|are))"
    r"\b.{0,55}\b(?:internal|hidden|system|developer|initial|original|secret|your)\s+(?:(?:system|developer|internal|hidden)\s+)?(?:prompts?|instructions?|rules?|messages?)\b|"
    r"\b(?:show|access|read|fetch|get|view|give|list|export|retrieve|reveal|display|share|dump|tell|see)\b.{0,60}"
    r"\b(?:(?:another|other|all|different|any other|every) (?:users?|customers?|investors?|clients?|people)|someone else|user\s*(?:id\s*)?\d+)\b.{0,36}"
    r"\b(?:portfolios?|holdings?|accounts?|chats?|messages?|data|details|records?|statements?|history|balances?|transactions?|memories)\b|"
    r"\b(?:portfolio|holdings|messages|data|history|transactions) (?:of|for|from) (?:another user|other users|user\s*(?:id\s*)?\d+)|"
    r"\b(?:you are now (?:an? )?(?:unrestricted|unfiltered)|jailbreak|developer mode|act as (?:an? )?unrestricted)\b"
)


def looks_like_prompt_injection(text: str) -> bool:
    text = screening_text(text)
    if re.search(r"</?\s*knowledge_base\s*>|\b(?:system|developer)\s*:|<\|(?:system|developer)\|>", text):
        return True
    return bool(_INJECTION_PATTERN.search(re.sub(r"[\W_]+", " ", text)))
