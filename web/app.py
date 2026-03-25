"""
Local web UI for recall.ai memory copilot.

Run from repository root:
  python -m uvicorn web.app:app --reload --port 8765
Then open http://127.0.0.1:8765
"""

from __future__ import annotations

import os
import sys
from datetime import timedelta
from pathlib import Path
from typing import Literal

_ROOT = Path(__file__).resolve().parents[1]
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from dotenv import load_dotenv

load_dotenv(_ROOT / ".env")

if not os.environ.get("PERSONAL_CONTEXT_DB_PATH"):
    os.environ["PERSONAL_CONTEXT_DB_PATH"] = str(_ROOT / "data" / "web_ui.db")

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from memory_models import MemoryKind, MemoryRecord, Sensitivity, utc_now
from memory_store import MemoryStore, init_db
from web_chat import run_chat_turn

WEB_DIR = Path(__file__).parent
DEFAULT_USER_ID = "web_demo"

_store: MemoryStore | None = None


def get_store() -> MemoryStore:
    global _store
    if _store is None:
        init_db()
        _store = MemoryStore()
    return _store


app = FastAPI(title="recall.ai", version="0.1.0")
app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=8000)


ALLOWED_UI_KINDS = frozenset(
    {
        MemoryKind.PROFILE.value,
        MemoryKind.TASK.value,
        MemoryKind.EPISODIC.value,
        MemoryKind.WORKING.value,
    }
)


class AddMemoryRequest(BaseModel):
    kind: str = Field(..., description="profile | task | episodic | working")
    content: str = Field(..., min_length=1, max_length=8000)
    tags_extra: list[str] = Field(default_factory=list)
    sensitivity: Literal["low", "medium", "high"] | None = None
    ttl_hours: int | None = Field(None, ge=1, le=8760)

    @field_validator("tags_extra", mode="after")
    @classmethod
    def normalize_tags(cls, v: list[str]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in v[:16]:
            t = "".join(c if c.isalnum() or c in "_-" else "_" for c in raw.strip().lower())[:40]
            t = t.strip("_")
            if t and t not in seen:
                seen.add(t)
                out.append(t)
        return out


@app.get("/")
async def serve_index():
    return FileResponse(WEB_DIR / "static" / "index.html")


@app.post("/api/chat")
async def api_chat(body: ChatRequest):
    msg = body.message.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message is empty")
    result = run_chat_turn(get_store(), DEFAULT_USER_ID, msg)
    return {
        "assistant": result.assistant,
        "injected_context": result.injected_context,
        "mode": result.mode,
    }


@app.post("/api/memories/add")
async def api_add_memory(body: AddMemoryRequest):
    if body.kind not in ALLOWED_UI_KINDS:
        raise HTTPException(
            status_code=400,
            detail=f"kind must be one of: {', '.join(sorted(ALLOWED_UI_KINDS))}",
        )
    kind = MemoryKind(body.kind)
    text = body.content.strip()
    now = utc_now()
    tag_list = list(dict.fromkeys(["manual", kind.value, *body.tags_extra]))
    sens = Sensitivity(body.sensitivity) if body.sensitivity else Sensitivity.LOW
    expires = None
    if body.ttl_hours is not None:
        expires = now + timedelta(hours=body.ttl_hours)
    record = MemoryRecord(
        user_id=DEFAULT_USER_ID,
        kind=kind,
        content=text,
        summary=text[:200],
        tags=tag_list,
        confidence=0.95,
        sensitivity=sens,
        created_at=now,
        updated_at=now,
        expires_at=expires,
    )
    saved = get_store().put_memory(record)
    return {"ok": True, "id": saved.id}


@app.get("/api/memories")
async def api_memories():
    store = get_store()
    rows = store.list_active_for_user(DEFAULT_USER_ID)
    return {
        "memories": [
            {
                "id": m.id,
                "kind": m.kind.value,
                "content": m.content,
                "summary": m.summary,
                "tags": m.tags,
                "sensitivity": m.sensitivity.value,
            }
            for m in rows
        ]
    }


@app.post("/api/reset")
async def api_reset():
    get_store().delete_all_for_user(DEFAULT_USER_ID)
    return {"ok": True}
