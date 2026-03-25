from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from memory_models import MemoryKind, MemoryRecord, MemoryStatus
from memory_store import MemoryStore


@dataclass
class ScoredMemory:
    memory: MemoryRecord
    score: float


def retrieve_candidates(
    store: MemoryStore,
    user_id: str,
    query: str | None,
) -> list[MemoryRecord]:
    q = (query or "").strip()
    base = store.list_active_for_user(user_id)
    if not q:
        return base[:80]
    tokens = _query_tokens(q)
    scored = []
    for m in base:
        if m.status == MemoryStatus.SUPERSEDED:
            continue
        if _is_expired(m):
            continue
        rel = _relevance_score(m, tokens, q.lower())
        scored.append((m, rel))
    scored.sort(key=lambda x: -x[1])
    return [m for m, _ in scored[:120]]


def _is_expired(m: MemoryRecord) -> bool:
    if m.expires_at is None:
        return False
    now = datetime.now(timezone.utc)
    exp = m.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    return exp < now


def _query_tokens(query: str) -> set[str]:
    return {
        t
        for t in "".join(c if c.isalnum() or c.isspace() else " " for c in query.lower()).split()
        if len(t) > 2
    }


def _relevance_score(m: MemoryRecord, tokens: set[str], q_lower: str) -> float:
    text = f"{m.content} {m.summary} {' '.join(m.tags)}".lower()
    overlap = sum(1 for t in tokens if t in text)
    if q_lower and q_lower in text:
        overlap += 3
    return float(overlap)


def score_memory(memory: MemoryRecord, query: str | None) -> float:
    q = (query or "").strip()
    tokens = _query_tokens(q) if q else set()
    relevance = _relevance_score(memory, tokens, q.lower()) if q else 1.0

    now = datetime.now(timezone.utc)
    updated = memory.updated_at
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    age_hours = max(0.0, (now - updated).total_seconds() / 3600.0)
    recency = 10.0 / (1.0 + age_hours / 24.0)

    kind_bonus = 0.0
    if memory.kind == MemoryKind.TASK:
        kind_bonus += 4.0
    elif memory.kind == MemoryKind.PROFILE:
        kind_bonus += 3.0
    elif memory.kind == MemoryKind.EPISODIC:
        kind_bonus += 1.5
    elif memory.kind == MemoryKind.WORKING:
        kind_bonus += 2.0

    confidence_bonus = max(0.0, memory.confidence) * 2.0

    penalty = 0.0
    if memory.status == MemoryStatus.SUPERSEDED:
        penalty += 100.0
    if _is_expired(memory):
        penalty += 50.0
    if memory.sensitivity.value == "high":
        penalty += 0.5

    return relevance + recency + kind_bonus + confidence_bonus - penalty


def top_memories(
    store: MemoryStore,
    user_id: str,
    query: str | None,
    limit: int = 8,
    kinds_filter: frozenset[MemoryKind] | None = None,
) -> list[MemoryRecord]:
    candidates = retrieve_candidates(store, user_id, query)
    if kinds_filter is not None:
        candidates = [m for m in candidates if m.kind in kinds_filter]
    ranked = sorted(
        (ScoredMemory(m, score_memory(m, query)) for m in candidates),
        key=lambda x: -x.score,
    )
    return [x.memory for x in ranked[:limit]]
