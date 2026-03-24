from memory_models import MemoryKind, MemoryRecord, MemoryStatus, Sensitivity, utc_now
from write_policy import (
    extract_candidate_memories,
    resolve_conflicts,
    should_store,
)


def test_should_store_rejects_small_talk() -> None:
    assert should_store("okay thanks") is False
    assert should_store("haha that was funny") is False
    assert should_store("hi there") is False


def test_should_store_accepts_preferences_and_tasks() -> None:
    assert should_store("I prefer vegetarian meals for dinner") is True
    assert should_store("Remind me to buy electrolyte gels this weekend") is True


def test_extract_task_memory() -> None:
    uid = "u1"
    cands = extract_candidate_memories(
        "Remind me to buy electrolyte gels this weekend",
        "Got it.",
        uid,
    )
    assert any(c.kind == MemoryKind.TASK for c in cands)


def test_extract_profile_memory() -> None:
    uid = "u1"
    cands = extract_candidate_memories(
        "I'm training for a half marathon and I prefer vegetarian meals.",
        "Nice goals!",
        uid,
    )
    assert any(c.kind == MemoryKind.PROFILE for c in cands)


def test_resolve_conflict_supersedes_diet_profile() -> None:
    old = MemoryRecord(
        id="old-1",
        user_id="u1",
        kind=MemoryKind.PROFILE,
        content="I am vegetarian and avoid meat.",
        summary="vegetarian",
        tags=["diet"],
        confidence=0.8,
        sensitivity=Sensitivity.LOW,
        created_at=utc_now(),
        updated_at=utc_now(),
        status=MemoryStatus.ACTIVE,
    )
    new = MemoryRecord(
        id="new-1",
        user_id="u1",
        kind=MemoryKind.PROFILE,
        content="I started eating fish, so I'm pescatarian now.",
        summary="pescatarian",
        tags=["diet"],
        confidence=0.8,
        sensitivity=Sensitivity.LOW,
        created_at=utc_now(),
        updated_at=utc_now(),
        status=MemoryStatus.ACTIVE,
    )
    res = resolve_conflicts(new, [old])
    assert "old-1" in res.supersede_ids
