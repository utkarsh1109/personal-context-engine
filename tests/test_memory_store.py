from memory_models import MemoryKind, MemoryRecord, Sensitivity, utc_now
from memory_store import MemoryStore, init_db


def test_delete_all_for_user(tmp_path) -> None:
    db = str(tmp_path / "d.db")
    init_db(db)
    store = MemoryStore(db)
    uid = "u1"
    store.put_memory(
        MemoryRecord(
            user_id=uid,
            kind=MemoryKind.PROFILE,
            content="test",
            confidence=0.8,
            sensitivity=Sensitivity.LOW,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
    )
    assert len(store.list_active_for_user(uid)) == 1
    store.delete_all_for_user(uid)
    assert store.list_active_for_user(uid) == []
