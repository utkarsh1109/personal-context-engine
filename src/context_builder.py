from __future__ import annotations

from memory_models import ContextPacket, MemoryKind, MemoryRecord
from memory_store import MemoryStore
from retriever import top_memories

# Prompt-budget caps (items per section)
MAX_PROFILE = 6
MAX_TASKS = 5
MAX_EPISODIC = 4


def build_context_packet(
    store: MemoryStore,
    user_id: str,
    query: str | None,
    *,
    top_k: int = 12,
) -> ContextPacket:
    ranked = top_memories(store, user_id, query, limit=top_k)
    store.update_last_accessed([m.id for m in ranked])

    profile_facts: list[str] = []
    active_tasks: list[str] = []
    recent_relevant_events: list[str] = []

    for m in ranked:
        line = (m.summary or m.content).strip()
        if len(line) > 220:
            line = line[:217] + "..."
        if m.kind == MemoryKind.PROFILE and len(profile_facts) < MAX_PROFILE:
            profile_facts.append(line)
        elif m.kind == MemoryKind.TASK and len(active_tasks) < MAX_TASKS:
            active_tasks.append(line)
        elif m.kind in (MemoryKind.EPISODIC, MemoryKind.WORKING) and len(recent_relevant_events) < MAX_EPISODIC:
            recent_relevant_events.append(line)

    # Ensure high-priority types appear: pull dedicated lists if sections sparse
    if len(active_tasks) < 2:
        for m in store.get_active_tasks(user_id):
            line = (m.summary or m.content).strip()
            if line not in active_tasks and len(active_tasks) < MAX_TASKS:
                active_tasks.append(line)

    if len(profile_facts) < 2:
        for m in store.get_profile_memories(user_id)[:MAX_PROFILE]:
            line = (m.summary or m.content).strip()
            if line not in profile_facts and len(profile_facts) < MAX_PROFILE:
                profile_facts.append(line)

    return ContextPacket(
        profile_facts=profile_facts[:MAX_PROFILE],
        active_tasks=active_tasks[:MAX_TASKS],
        recent_relevant_events=recent_relevant_events[:MAX_EPISODIC],
    )
