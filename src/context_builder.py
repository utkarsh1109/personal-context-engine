from __future__ import annotations

from memory_models import ContextPacket, MemoryKind, MemoryRecord
from memory_store import MemoryStore
from retriever import top_memories

# Prompt-budget caps (items per section)
MAX_PROFILE = 6
MAX_TASKS = 5
MAX_EPISODIC = 4


def _kinds_filter_for_focus(focus_kinds: frozenset[MemoryKind]) -> frozenset[MemoryKind]:
    """Episodic section also includes WORKING memories."""
    s = set(focus_kinds)
    if MemoryKind.EPISODIC in s:
        s.add(MemoryKind.WORKING)
    return frozenset(s)


def build_context_packet(
    store: MemoryStore,
    user_id: str,
    query: str | None,
    *,
    top_k: int = 12,
    focus_kinds: frozenset[MemoryKind] | None = None,
) -> ContextPacket:
    kinds_filter = _kinds_filter_for_focus(focus_kinds) if focus_kinds is not None else None
    ranked = top_memories(store, user_id, query, limit=top_k, kinds_filter=kinds_filter)
    store.update_last_accessed([m.id for m in ranked])

    profile_facts: list[str] = []
    active_tasks: list[str] = []
    recent_relevant_events: list[str] = []

    allow_profile = focus_kinds is None or MemoryKind.PROFILE in focus_kinds
    allow_task = focus_kinds is None or MemoryKind.TASK in focus_kinds
    allow_episodic = focus_kinds is None or MemoryKind.EPISODIC in focus_kinds

    for m in ranked:
        line = (m.summary or m.content).strip()
        if len(line) > 220:
            line = line[:217] + "..."
        if allow_profile and m.kind == MemoryKind.PROFILE and len(profile_facts) < MAX_PROFILE:
            profile_facts.append(line)
        elif allow_task and m.kind == MemoryKind.TASK and len(active_tasks) < MAX_TASKS:
            active_tasks.append(line)
        elif (
            allow_episodic
            and m.kind in (MemoryKind.EPISODIC, MemoryKind.WORKING)
            and len(recent_relevant_events) < MAX_EPISODIC
        ):
            recent_relevant_events.append(line)

    if focus_kinds is None:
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
    else:
        if allow_task and len(active_tasks) < MAX_TASKS:
            for m in store.get_active_tasks(user_id):
                line = (m.summary or m.content).strip()
                if line not in active_tasks and len(active_tasks) < MAX_TASKS:
                    active_tasks.append(line)
        if allow_profile and len(profile_facts) < MAX_PROFILE:
            for m in store.get_profile_memories(user_id)[:MAX_PROFILE]:
                line = (m.summary or m.content).strip()
                if line not in profile_facts and len(profile_facts) < MAX_PROFILE:
                    profile_facts.append(line)
        if allow_episodic and len(recent_relevant_events) < MAX_EPISODIC:
            for m in store.search_memories(
                user_id,
                query=query,
                kinds=[MemoryKind.EPISODIC, MemoryKind.WORKING],
                limit=30,
            ):
                line = (m.summary or m.content).strip()
                if len(line) > 220:
                    line = line[:217] + "..."
                if line not in recent_relevant_events and len(recent_relevant_events) < MAX_EPISODIC:
                    recent_relevant_events.append(line)

    profile_set = set(profile_facts)
    active_tasks = [t for t in active_tasks if t not in profile_set]
    event_set = set(profile_facts) | set(active_tasks)
    recent_relevant_events = [e for e in recent_relevant_events if e not in event_set]

    return ContextPacket(
        profile_facts=profile_facts[:MAX_PROFILE],
        active_tasks=active_tasks[:MAX_TASKS],
        recent_relevant_events=recent_relevant_events[:MAX_EPISODIC],
    )
