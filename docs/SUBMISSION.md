# Submission guide (for reviewers)

This document maps the take-home prompt to this repository and lists exactly what to run.

## Challenge checklist

| # | Requirement | Where it lives |
|---|-------------|----------------|
| 1 | **Research** Agent SDKs online | [research.md](research.md) |
| 2 | **Gaps** in memory SDKs (Mem0, Supermemory, etc.) for personal assistants | [gap-analysis.md](gap-analysis.md) |
| 3 | **New context implementation** for Claude Agent SDK | `src/` — store, retriever, context builder, write policy, `claude_adapter.py`, `demo.py` |

## What “context implementation” means here

1. **What to remember** — write policy after each turn.  
2. **How to store it** — typed `MemoryRecord` rows in SQLite.  
3. **How to retrieve it** — retriever scores candidates.  
4. **What goes into the prompt** — compact, capped context packet via `UserPromptSubmit` → `additionalContext`.

## Quick run (no API key required)

```bash
python -m venv .venv
# activate venv, then:
pip install -r requirements.txt
python src/demo.py --dry-run
python -m pytest
```

## Full demo (live Claude + Agent SDK)

Set `ANTHROPIC_API_KEY` in `.env` (see `.env.example`), then:

```bash
python src/demo.py
```

## Optional web UI

Same memory pipeline; uses **Anthropic Messages API** (or simulated mode) for chat bubbles:

```bash
python -m uvicorn web.app:app --reload --port 8765
```

Open `http://127.0.0.1:8765`. The in-browser product name is **recall.ai**; the core library story is **Personal Context Engine** as described in the root README.

## Key files (PDF-aligned)

| File | Role |
|------|------|
| `src/memory_models.py` | `MemoryRecord`, `ContextPacket`, enums |
| `src/memory_store.py` | SQLite CRUD, search, supersede |
| `src/retriever.py` | Candidate retrieval + scoring |
| `src/context_builder.py` | `build_context_packet` → structured string |
| `src/write_policy.py` | `extract_candidate_memories`, `resolve_conflicts`, ignore/store heuristics |
| `src/claude_adapter.py` | Hooks + `run_agent_turn` |
| `src/demo.py` | End-to-end scripted conversation |

## Suggested 5-turn validation

See **Expected demo (5-turn script)** in the root [README.md](../README.md). After turn 4 (restart), SQLite should still surface vegetarian + half-marathon + task context on turn 5.

## What we intentionally did *not* do

- No multi-service architecture, no vector DB requirement, no wrapping Mem0/Supermemory APIs as the core design.
- No raw full-chat dump into the model context; injection is **ranked + capped**.

## Contact bundle for candidate

When sending the repo link, include:

1. **Repository URL** (and optional tag/commit: “frozen submission at …”).  
2. **Commands above** for dry-run + pytest (reviewer can validate without keys).  
3. Note that **`.env` is gitignored**; add your own key for live `demo.py` / web UI.
