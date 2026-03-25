from __future__ import annotations

import re
from dataclasses import dataclass

from memory_models import MemoryKind, MemoryRecord, MemoryStatus, utc_now


FILLER_PATTERNS = re.compile(
    r"^(thanks|thank you|ok(ay)?|cool|nice|lol|haha|hehe)\b|"
    r"^(can you (repeat|say that again))|"
    r"^(hi|hello|hey)\b",
    re.I,
)

TASK_MARKERS = re.compile(
    r"\b(remind me|don't forget|do not forget|need to|have to|must|should buy|pick up|call|email|schedule|deadline|by (monday|tuesday|wednesday|thursday|friday|saturday|sunday|weekend))\b",
    re.I,
)

PREFERENCE_MARKERS = re.compile(
    r"\b(i prefer|i like|i don'?t like|i want|i need|i am|i'm|i eat|i do not eat|actually|moved to|live in|training for|vegetarian|vegan|pescatarian)\b",
    re.I,
)

CORRECTION_MARKERS = re.compile(r"\b(actually|correction|instead|changed my mind|no longer|not anymore|update:|wrong)\b", re.I)

# Overlapping domains for profile conflict detection
DOMAIN_KEYWORDS: dict[str, frozenset[str]] = {
    "diet": frozenset({"vegetarian", "vegan", "pescatarian", "fish", "meat", "eat", "diet", "food", "meal"}),
    "location": frozenset({"live", "moved", "boston", "york", "city", "address"}),
    "fitness": frozenset({"marathon", "run", "training", "gym", "workout", "race"}),
}


def should_store(text: str) -> bool:
    t = (text or "").strip()
    if len(t) < 12:
        return False
    if FILLER_PATTERNS.search(t):
        return False
    if re.search(r"\b(meal plan|plan for tomorrow|suggest (a |some )?(meal|plan))\b", t, re.I):
        return True
    if TASK_MARKERS.search(t):
        return True
    if PREFERENCE_MARKERS.search(t):
        return True
    if CORRECTION_MARKERS.search(t):
        return True
    return False


def _tokens(s: str) -> set[str]:
    return {
        x
        for x in re.findall(r"[a-z0-9]+", s.lower())
        if len(x) > 2
    }


def _detect_domains(text: str) -> set[str]:
    t = _tokens(text)
    found: set[str] = set()
    for domain, kws in DOMAIN_KEYWORDS.items():
        if t & kws:
            found.add(domain)
    return found


def extract_candidate_memories(
    user_message: str,
    assistant_message: str,
    user_id: str,
) -> list[MemoryRecord]:
    """Heuristic extraction of durable memories from one turn."""
    candidates: list[MemoryRecord] = []
    u = (user_message or "").strip()
    if not should_store(u):
        return candidates

    now = utc_now()
    tags = list(_detect_domains(u))

    if TASK_MARKERS.search(u):
        candidates.append(
            MemoryRecord(
                user_id=user_id,
                kind=MemoryKind.TASK,
                content=u,
                summary=u[:200],
                tags=tags or ["task"],
                confidence=0.75,
                created_at=now,
                updated_at=now,
            )
        )

    if PREFERENCE_MARKERS.search(u) and not TASK_MARKERS.search(u):
        candidates.append(
            MemoryRecord(
                user_id=user_id,
                kind=MemoryKind.PROFILE,
                content=u,
                summary=u[:200],
                tags=tags or ["profile"],
                confidence=0.7,
                created_at=now,
                updated_at=now,
            )
        )
    elif PREFERENCE_MARKERS.search(u) and TASK_MARKERS.search(u):
        # Long utterance may contain both; add profile slice if preference-like clause exists
        if re.search(r"\b(i prefer|i am|i'm|vegetarian|vegan|training for)\b", u, re.I):
            candidates.append(
                MemoryRecord(
                    user_id=user_id,
                    kind=MemoryKind.PROFILE,
                    content=u,
                    summary=u[:200],
                    tags=tags or ["profile"],
                    confidence=0.65,
                    created_at=now,
                    updated_at=now,
                )
            )

    if re.search(r"\b(asked about|yesterday|last week|mentioned)\b", u, re.I):
        candidates.append(
            MemoryRecord(
                user_id=user_id,
                kind=MemoryKind.EPISODIC,
                content=u,
                summary=u[:200],
                tags=tags + ["episodic"],
                confidence=0.55,
                created_at=now,
                updated_at=now,
            )
        )

    # Episodic: meal plan / planning requests without strong task marker
    if re.search(r"\b(meal plan|plan for tomorrow|suggest)\b", u, re.I) and MemoryKind.EPISODIC not in {c.kind for c in candidates}:
        if not candidates or all(c.kind == MemoryKind.TASK for c in candidates):
            candidates.append(
                MemoryRecord(
                    user_id=user_id,
                    kind=MemoryKind.EPISODIC,
                    content=u,
                    summary=u[:200],
                    tags=tags + ["planning"],
                    confidence=0.5,
                    created_at=now,
                    updated_at=now,
                )
            )

    # Same sentence matched both "task" and "profile" heuristics: keep profile only
    profile_texts = {c.content for c in candidates if c.kind == MemoryKind.PROFILE}
    candidates = [
        c
        for c in candidates
        if not (c.kind == MemoryKind.TASK and c.content in profile_texts)
    ]

    # Deduplicate by kind+content fingerprint
    seen: set[tuple[str, str]] = set()
    unique: list[MemoryRecord] = []
    for c in candidates:
        key = (c.kind.value, c.content[:120])
        if key in seen:
            continue
        seen.add(key)
        unique.append(c)
    return unique


@dataclass
class ConflictResolution:
    to_save: MemoryRecord
    supersede_ids: list[str]


def resolve_conflicts(
    candidate: MemoryRecord,
    existing_memories: list[MemoryRecord],
) -> ConflictResolution:
    """If candidate contradicts an active profile in the same domain, mark supersede."""
    supersede_ids: list[str] = []
    if candidate.kind != MemoryKind.PROFILE:
        return ConflictResolution(to_save=candidate, supersede_ids=[])

    cand_domains = _detect_domains(candidate.content)
    cand_toks = _tokens(candidate.content)
    for ex in existing_memories:
        if ex.status != MemoryStatus.ACTIVE:
            continue
        if ex.kind != MemoryKind.PROFILE:
            continue
        ex_domains = _detect_domains(ex.content)
        if cand_domains and ex_domains and not (cand_domains & ex_domains):
            continue
        overlap = len(cand_toks & _tokens(ex.content))
        if overlap >= 2 or (cand_domains & ex_domains):
            if _contradiction_heuristic(candidate.content, ex.content):
                supersede_ids.append(ex.id)
    return ConflictResolution(to_save=candidate, supersede_ids=supersede_ids)


def _contradiction_heuristic(new: str, old: str) -> bool:
    """Rough signal that new profile updates old (same domain, correction or diet shift)."""
    if CORRECTION_MARKERS.search(new):
        return True
    n, o = new.lower(), old.lower()
    diet_pairs = [
        ("vegetarian", "fish"),
        ("vegetarian", "meat"),
        ("vegan", "fish"),
        ("vegan", "meat"),
        ("pescatarian", "vegetarian"),
    ]
    for a, b in diet_pairs:
        if (a in o and b in n) or (b in o and a in n and "fish" in n):
            return True
    if "half marathon" in o and "marathon" in n and "half" not in n:
        return True
    if "boston" in n and "boston" not in o and ("live" in n or "moved" in n):
        return True
    return overlap_ratio(new, old) >= 0.25


def overlap_ratio(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    return inter / max(len(ta), len(tb))
