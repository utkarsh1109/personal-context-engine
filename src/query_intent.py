"""
Heuristic routing: which memory kinds should appear in the injected context for this query.

Used by the web UI chat path only. When None, the context builder uses all kinds (default).

Tuning: adjust patterns when real usage shows false positives/negatives.
"""

from __future__ import annotations

import re

from memory_models import MemoryKind

# Strong task / obligation / scheduling language
_TASK = re.compile(
    r"\b("
    r"what (do i|should i|did i) (have to|need to)|"
    r"what was i supposed to do|"
    r"supposed to do|"
    r"remind me|"
    r"\bto-?do\b|"
    r"deadline|due (on|by)|"
    r"this weekend|next weekend|today i need|"
    r"my tasks?\b|anything i (have to|need to)"
    r")\b",
    re.I,
)

# Stable facts / preferences / identity
_PROFILE = re.compile(
    r"\b("
    r"my preference|i prefer|i don'?t like|"
    r"remember i |"
    r"what (am i|kind of)|"
    r"i'?m (a |an )|"
    r"my (diet|job|role)|"
    r"training for"
    r")\b",
    re.I,
)

# Past conversation / time-relative recall
_EPISODIC = re.compile(
    r"\b("
    r"last time|"
    r"we (talked|discussed|said)|"
    r"yesterday|earlier today|earlier this week|"
    r"what did we"
    r")\b",
    re.I,
)


def infer_injection_focus(query: str) -> frozenset[MemoryKind] | None:
    """
    Return a set of memory kinds to inject for this user message, or None for full context.

    None means: no clear single-category intent — include profile, tasks, and episodic as today.

    WORKING is not returned here; when EPISODIC is focused, context_builder expands to include
    WORKING rows alongside episodic.
    """
    q = (query or "").strip()
    if len(q) < 4:
        return None

    t = bool(_TASK.search(q))
    p = bool(_PROFILE.search(q))
    e = bool(_EPISODIC.search(q))

    # More than one category → ambiguous, show full context
    hits = sum([t, p, e])
    if hits >= 2:
        return None
    if hits == 0:
        return None

    if t:
        return frozenset({MemoryKind.TASK})
    if p:
        return frozenset({MemoryKind.PROFILE})
    if e:
        return frozenset({MemoryKind.EPISODIC})
    return None
