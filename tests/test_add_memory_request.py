"""Pydantic model for POST /api/memories/add (import from web package)."""

from web.app import AddMemoryRequest


def test_add_memory_request_normalizes_tags() -> None:
    m = AddMemoryRequest(
        kind="profile",
        content="hello",
        tags_extra=["  Constraint ", "constraint", "x" * 50],
    )
    assert "constraint" in m.tags_extra
    assert len([t for t in m.tags_extra if "x" in t]) == 1


def test_ttl_hours_bounds() -> None:
    from pydantic import ValidationError

    AddMemoryRequest(kind="task", content="x", ttl_hours=24)
    try:
        AddMemoryRequest(kind="task", content="x", ttl_hours=0)
        raise AssertionError("expected validation error")
    except ValidationError:
        pass
