from datetime import timedelta

from memory_models import MemoryKind, MemoryRecord, MemoryStatus, Sensitivity, utc_now
from memory_store import MemoryStore, init_db
from retriever import score_memory, top_memories


def test_top_memories_prefers_tasks_and_profile(tmp_path) -> None:
    db = str(tmp_path / "t.db")
    init_db(db)
    store = MemoryStore(db)
    uid = "u1"
    now = utc_now()
    old = now - timedelta(days=10)

    store.put_memory(
        MemoryRecord(
            user_id=uid,
            kind=MemoryKind.EPISODIC,
            content="Random old chat about the weather",
            tags=["chit"],
            confidence=0.5,
            sensitivity=Sensitivity.LOW,
            created_at=old,
            updated_at=old,
        )
    )
    t = store.put_memory(
        MemoryRecord(
            user_id=uid,
            kind=MemoryKind.TASK,
            content="Buy electrolyte gels this weekend",
            tags=["task"],
            confidence=0.8,
            sensitivity=Sensitivity.LOW,
            created_at=now,
            updated_at=now,
        )
    )
    p = store.put_memory(
        MemoryRecord(
            user_id=uid,
            kind=MemoryKind.PROFILE,
            content="Prefers vegetarian meals",
            tags=["diet"],
            confidence=0.9,
            sensitivity=Sensitivity.LOW,
            created_at=now,
            updated_at=now,
        )
    )

    ranked = top_memories(store, uid, "What should I eat before my long run?", limit=5)
    ids = [m.id for m in ranked]
    assert p.id in ids
    assert t.id in ids
    assert ids.index(t.id) < ids.index(
        next(m.id for m in ranked if "weather" in m.content)
    )


def test_score_memory_penalizes_superseded(tmp_path) -> None:
    db = str(tmp_path / "t2.db")
    init_db(db)
    store = MemoryStore(db)
    m = MemoryRecord(
        user_id="u",
        kind=MemoryKind.PROFILE,
        content="vegetarian meals",
        confidence=0.9,
        sensitivity=Sensitivity.LOW,
        status=MemoryStatus.SUPERSEDED,
    )
    store.put_memory(m)
    loaded = store.get_memory(m.id)
    assert loaded is not None
    s = score_memory(loaded, "vegetarian")
    assert s < -50
