from memory_models import MemoryKind, MemoryRecord, Sensitivity, utc_now
from memory_store import MemoryStore, init_db
from context_builder import build_context_packet


def test_context_packet_sections_and_caps(tmp_path) -> None:
    db = str(tmp_path / "c.db")
    init_db(db)
    store = MemoryStore(db)
    uid = "u1"
    now = utc_now()

    for i in range(10):
        store.put_memory(
            MemoryRecord(
                user_id=uid,
                kind=MemoryKind.PROFILE,
                content=f"Profile fact number {i} about vegetarian and running",
                tags=["diet"],
                confidence=0.8,
                sensitivity=Sensitivity.LOW,
                created_at=now,
                updated_at=now,
            )
        )

    store.put_memory(
        MemoryRecord(
            user_id=uid,
            kind=MemoryKind.TASK,
            content="Buy gels this weekend",
            tags=["task"],
            confidence=0.85,
            sensitivity=Sensitivity.LOW,
            created_at=now,
            updated_at=now,
        )
    )

    packet = build_context_packet(store, uid, "vegetarian long run food")
    text = packet.to_additional_context()
    assert "User profile" in text
    assert "Active tasks" in text
    assert len(packet.profile_facts) <= 6
    assert len(packet.active_tasks) <= 5


def test_focus_kinds_tasks_only_excludes_profile_from_packet(tmp_path) -> None:
    db = str(tmp_path / "focus.db")
    init_db(db)
    store = MemoryStore(db)
    uid = "u1"
    now = utc_now()
    store.put_memory(
        MemoryRecord(
            user_id=uid,
            kind=MemoryKind.PROFILE,
            content="I am vegetarian",
            tags=["diet"],
            confidence=0.9,
            sensitivity=Sensitivity.LOW,
            created_at=now,
            updated_at=now,
        )
    )
    store.put_memory(
        MemoryRecord(
            user_id=uid,
            kind=MemoryKind.TASK,
            content="Buy gels this weekend",
            tags=["task"],
            confidence=0.85,
            sensitivity=Sensitivity.LOW,
            created_at=now,
            updated_at=now,
        )
    )
    packet = build_context_packet(
        store,
        uid,
        "what do I have to do this weekend?",
        focus_kinds=frozenset({MemoryKind.TASK}),
    )
    assert packet.profile_facts == []
    assert len(packet.active_tasks) >= 1
    assert "gels" in " ".join(packet.active_tasks).lower()
