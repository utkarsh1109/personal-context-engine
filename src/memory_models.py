from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MemoryKind(str, Enum):
    PROFILE = "profile"
    EPISODIC = "episodic"
    TASK = "task"
    WORKING = "working"


class MemoryStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    SUPERSEDED = "superseded"


class Sensitivity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class MemoryRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    kind: MemoryKind
    content: str
    summary: str = ""
    tags: list[str] = Field(default_factory=list)
    confidence: float = 0.8
    sensitivity: Sensitivity = Sensitivity.LOW
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    last_accessed_at: datetime | None = None
    expires_at: datetime | None = None
    status: MemoryStatus = MemoryStatus.ACTIVE
    supersedes: str | None = None


class ContextPacket(BaseModel):
    """Structured slice of memory for prompt injection."""

    profile_facts: list[str] = Field(default_factory=list)
    active_tasks: list[str] = Field(default_factory=list)
    recent_relevant_events: list[str] = Field(default_factory=list)

    def to_additional_context(self) -> str:
        lines: list[str] = [
            "## Personal context (from memory engine)",
            "",
            "### User profile",
        ]
        if self.profile_facts:
            for f in self.profile_facts:
                lines.append(f"- {f}")
        else:
            lines.append("- (none)")
        lines.extend(["", "### Active tasks"])
        if self.active_tasks:
            for t in self.active_tasks:
                lines.append(f"- {t}")
        else:
            lines.append("- (none)")
        lines.extend(["", "### Relevant recent events"])
        if self.recent_relevant_events:
            for e in self.recent_relevant_events:
                lines.append(f"- {e}")
        else:
            lines.append("- (none)")
        return "\n".join(lines)
