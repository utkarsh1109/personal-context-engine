from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from memory_models import MemoryKind, MemoryRecord, MemoryStatus, Sensitivity, utc_now


def default_db_path() -> str:
    env = os.environ.get("PERSONAL_CONTEXT_DB_PATH")
    if env:
        return env
    root = Path(__file__).resolve().parents[1]
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return str(data_dir / "memories.db")


def _dt_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc).isoformat()
    return dt.isoformat()


def _parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s)


class MemoryStore:
    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or default_db_path()
        init_db(self.db_path)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def put_memory(self, memory: MemoryRecord) -> MemoryRecord:
        if not memory.summary and memory.content:
            memory = memory.model_copy(update={"summary": memory.content[:200]})
        memory = memory.model_copy(update={"updated_at": utc_now()})
        row = _record_to_row(memory)
        with self._conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO memories (
                    id, user_id, kind, content, summary, tags, confidence, sensitivity,
                    created_at, updated_at, last_accessed_at, expires_at, status, supersedes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                row,
            )
        return memory

    def get_memory(self, memory_id: str) -> MemoryRecord | None:
        with self._conn() as conn:
            cur = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,))
            r = cur.fetchone()
        return _row_to_record(r) if r else None

    def search_memories(
        self,
        user_id: str,
        query: str | None = None,
        kinds: list[MemoryKind] | None = None,
        limit: int = 200,
        status: MemoryStatus | None = MemoryStatus.ACTIVE,
    ) -> list[MemoryRecord]:
        clauses = ["user_id = ?"]
        params: list = [user_id]
        if status:
            clauses.append("status = ?")
            params.append(status.value)
        if kinds:
            placeholders = ",".join("?" * len(kinds))
            clauses.append(f"kind IN ({placeholders})")
            params.extend(k.value for k in kinds)
        sql = "SELECT * FROM memories WHERE " + " AND ".join(clauses) + " ORDER BY updated_at DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        with self._conn() as conn:
            cur = conn.execute(sql, params)
            rows = cur.fetchall()
        results = [_row_to_record(r) for r in rows if r]
        if query:
            q_tokens = _tokenize(query)
            if q_tokens:

                def overlap_score(m: MemoryRecord) -> int:
                    text = f"{m.content} {m.summary} {' '.join(m.tags)}".lower()
                    return sum(1 for t in q_tokens if t in text)

                results.sort(key=lambda m: (-overlap_score(m), -m.updated_at.timestamp()))
        return results

    def get_active_tasks(self, user_id: str) -> list[MemoryRecord]:
        return self.search_memories(
            user_id,
            kinds=[MemoryKind.TASK],
            limit=50,
            status=MemoryStatus.ACTIVE,
        )

    def get_profile_memories(self, user_id: str) -> list[MemoryRecord]:
        return self.search_memories(
            user_id,
            kinds=[MemoryKind.PROFILE],
            limit=100,
            status=MemoryStatus.ACTIVE,
        )

    def supersede_memory(self, old_id: str, new_id: str) -> None:
        now = _dt_iso(utc_now())
        with self._conn() as conn:
            conn.execute(
                "UPDATE memories SET status = ?, updated_at = ? WHERE id = ?",
                (MemoryStatus.SUPERSEDED.value, now, old_id),
            )
            conn.execute(
                "UPDATE memories SET supersedes = ? WHERE id = ?",
                (old_id, new_id),
            )

    def update_last_accessed(self, memory_ids: list[str]) -> None:
        if not memory_ids:
            return
        now = _dt_iso(utc_now())
        with self._conn() as conn:
            conn.executemany(
                "UPDATE memories SET last_accessed_at = ? WHERE id = ?",
                [(now, mid) for mid in memory_ids],
            )

    def list_active_for_user(self, user_id: str) -> list[MemoryRecord]:
        return self.search_memories(user_id, query=None, limit=500, status=MemoryStatus.ACTIVE)

    def delete_all_for_user(self, user_id: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM memories WHERE user_id = ?", (user_id,))


def init_db(db_path: str | None = None) -> None:
    path = db_path or default_db_path()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                content TEXT NOT NULL,
                summary TEXT,
                tags TEXT,
                confidence REAL NOT NULL,
                sensitivity TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_accessed_at TEXT,
                expires_at TEXT,
                status TEXT NOT NULL,
                supersedes TEXT
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_user ON memories(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_user_kind ON memories(user_id, kind)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_memories_user_status ON memories(user_id, status)")
        conn.commit()
    finally:
        conn.close()


def _record_to_row(m: MemoryRecord) -> tuple:
    return (
        m.id,
        m.user_id,
        m.kind.value,
        m.content,
        m.summary,
        json.dumps(m.tags),
        m.confidence,
        m.sensitivity.value,
        _dt_iso(m.created_at),
        _dt_iso(m.updated_at),
        _dt_iso(m.last_accessed_at),
        _dt_iso(m.expires_at),
        m.status.value,
        m.supersedes,
    )


def _row_to_record(r: sqlite3.Row) -> MemoryRecord:
    tags_raw = r["tags"] or "[]"
    try:
        tags = json.loads(tags_raw)
    except json.JSONDecodeError:
        tags = []
    return MemoryRecord(
        id=r["id"],
        user_id=r["user_id"],
        kind=MemoryKind(r["kind"]),
        content=r["content"],
        summary=r["summary"] or "",
        tags=list(tags) if isinstance(tags, list) else [],
        confidence=float(r["confidence"]),
        sensitivity=Sensitivity(r["sensitivity"]),
        created_at=_parse_dt(r["created_at"]) or utc_now(),
        updated_at=_parse_dt(r["updated_at"]) or utc_now(),
        last_accessed_at=_parse_dt(r["last_accessed_at"]),
        expires_at=_parse_dt(r["expires_at"]),
        status=MemoryStatus(r["status"]),
        supersedes=r["supersedes"],
    )


def _tokenize(text: str) -> list[str]:
    return [t for t in "".join(c if c.isalnum() or c.isspace() else " " for c in text.lower()).split() if len(t) > 2]
