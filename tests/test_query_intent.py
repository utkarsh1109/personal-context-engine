from memory_models import MemoryKind
from query_intent import infer_injection_focus


def test_weekend_obligation_focuses_tasks() -> None:
    f = infer_injection_focus("what do I have to do this weekend?")
    assert f == frozenset({MemoryKind.TASK})


def test_supposed_to_do_focuses_tasks() -> None:
    f = infer_injection_focus("What was I supposed to do today?")
    assert f == frozenset({MemoryKind.TASK})


def test_profile_question_focuses_profile() -> None:
    f = infer_injection_focus("What is my preference for breakfast?")
    assert f == frozenset({MemoryKind.PROFILE})


def test_last_time_focuses_episodic() -> None:
    f = infer_injection_focus("Last time we discussed the API, what did we decide?")
    assert f == frozenset({MemoryKind.EPISODIC})


def test_short_or_ambiguous_returns_none() -> None:
    assert infer_injection_focus("hi") is None
    assert infer_injection_focus("") is None


def test_mixed_intent_returns_none() -> None:
    """Task + episodic cues → full context."""
    f = infer_injection_focus(
        "Last time we talked, what do I need to do about the deadline this weekend?"
    )
    assert f is None
