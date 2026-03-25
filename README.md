# Personal Context Engine (Claude Agent SDK)

**One-line story:** A Personal Context Engine for Claude Agent SDK that improves memory for personal assistants by separating **memory types**, applying **selective write policies**, resolving **stale/conflicting** memories, and injecting only a **small, curated** context block each turn.

Take-home submission: **research** → **gap analysis** → **implementation** with hooks-based injection and post-turn writeback. Optional **local web UI** (branded *recall.ai* in the browser) demonstrates the same memory pipeline with the Anthropic Messages API for easy manual testing.

---

## Problem

General-purpose memory SDKs (e.g. Mem0, Supermemory) are strong at **persisting and searching** memory. A **personal assistant** also needs **memory governance**:

- Explicit **memory types** (profile, tasks, episodic, working), not a flat bag of facts.
- A **write policy** so chit-chat does not pollute storage.
- **Conflict handling** when the user corrects earlier facts (e.g. diet preferences).
- **Task continuity** for reminders and follow-ups.
- **Prompt-budget-aware** context: only a small, relevant slice should reach the model each turn (avoid context rot).

---

## Solution

| Capability | Implementation |
|------------|----------------|
| Typed storage | `MemoryKind`, `MemoryRecord`, sensitivity, expiry, `supersedes` / `status` — [`src/memory_models.py`](src/memory_models.py) |
| SQLite store | `init_db`, `put_memory`, search, profile/tasks, supersede — [`src/memory_store.py`](src/memory_store.py) |
| Retrieval & ranking | Keyword relevance, recency, kind/confidence bonuses, penalties — [`src/retriever.py`](src/retriever.py) |
| Context packet | Structured profile / tasks / episodic with **hard caps** — [`src/context_builder.py`](src/context_builder.py) |
| Write policy & conflicts | Heuristics + profile supersession — [`src/write_policy.py`](src/write_policy.py) |
| Agent SDK integration | `UserPromptSubmit` → `additionalContext`; post-turn writeback — [`src/claude_adapter.py`](src/claude_adapter.py) |

**Extra (beyond minimal take-home):** [`src/query_intent.py`](src/query_intent.py) narrows injected sections for clear task/profile/episodic queries in the **web UI** path only; the Agent SDK adapter uses the **full** three-section packet by default.

---

## Architecture

```mermaid
flowchart LR
  subgraph pre [Before model turn]
    U[User message]
    R[Retriever]
    CB[Context builder]
    U --> R --> CB
  end
  subgraph sdk [Claude Agent SDK]
    H[UserPromptSubmit hook]
    CC[ClaudeSDKClient]
    CB --> H
    H --> CC
  end
  subgraph post [After model turn]
    WP[Write policy]
    MS[(SQLite)]
    CC --> WP --> MS
  end
  MS --> R
```

**Flow:** user message → retrieve/rank → format context packet → hook injects `additionalContext` → model replies → assistant text is processed → new rows saved or older rows **superseded**.

---

## Expected demo (5-turn script)

The reference conversation the implementation is designed to support:

1. **Turn 1** — User: training for a half marathon + vegetarian preference → store **profile**-style facts.  
2. **Turn 2** — User asks for a meal plan → **retrieve** diet + training context.  
3. **Turn 3** — User asks to buy electrolyte gels this weekend → store **task**.  
4. **Turn 4** — Restart the app (persistence via SQLite).  
5. **Turn 5** — User asks what to eat before a long run → **retrieve** vegetarian + training (+ task if relevant).

Run the scripted demo:

```bash
python src/demo.py
```

Offline / CI (no live Claude):

```bash
python src/demo.py --dry-run
```

---

## Setup (virtual environment)

**Windows (PowerShell)** — from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

If script execution is blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or use **cmd**: `.\.venv\Scripts\activate.bat`.

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add `ANTHROPIC_API_KEY` in `.env` only if you want **live** Claude in `demo.py` or the web UI. Never commit `.env`.

---

## Tests

```bash
python -m pytest
```

Core logic is covered in `tests/test_write_policy.py`, `tests/test_retriever.py`, `tests/test_context_builder.py`, plus `test_memory_store.py`, `test_query_intent.py`, and API contract tests.

---

## Optional web UI (localhost)

Supplementary demo: chat in the browser with the same retrieval → context packet → (Messages API or simulated) → writeback pipeline.

```bash
python -m uvicorn web.app:app --reload --port 8765
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Without `ANTHROPIC_API_KEY`, replies are **simulated**; memory still runs. Uses `data/web_ui.db` by default unless `PERSONAL_CONTEXT_DB_PATH` is set.

| Variable | Purpose |
|----------|---------|
| `PERSONAL_CONTEXT_DB_PATH` | SQLite path (demo defaults to `./data/memories.db`; web UI defaults to `./data/web_ui.db`) |
| `PERSONAL_CONTEXT_DEMO_DB` | Override demo DB path |

---

## Why this is different from Mem0 / Supermemory

Those systems are strong **memory foundations** for products. This repo focuses on **assistant-specific context governance**: typed memories, **selective writeback**, **supersession** of stale facts, boosting **active tasks**, and assembling a **small, structured** `additionalContext` block per turn instead of dumping full history or unbounded retrieval. It is meant to **complement** such systems, not replace their broader platform features.

---

## Documentation map (take-home deliverables)

| Ask | Artifact |
|-----|----------|
| Research Agent SDKs | [docs/research.md](docs/research.md) |
| Gaps vs memory SDKs | [docs/gap-analysis.md](docs/gap-analysis.md) |
| Design & tradeoffs | [docs/design.md](docs/design.md) |
| Reviewer checklist & repo layout | [docs/SUBMISSION.md](docs/SUBMISSION.md) |

---

## Project layout

```
personal-context-engine/
├── README.md
├── requirements.txt
├── .env.example
├── docs/
│   ├── research.md
│   ├── gap-analysis.md
│   ├── design.md
│   └── SUBMISSION.md
├── src/
│   ├── memory_models.py
│   ├── memory_store.py
│   ├── retriever.py
│   ├── context_builder.py
│   ├── write_policy.py
│   ├── claude_adapter.py
│   ├── query_intent.py      # optional: focused injection for web UI
│   ├── web_chat.py          # web: one turn + Messages API / simulate
│   └── demo.py
├── web/
│   ├── app.py
│   └── static/index.html
└── tests/
    └── test_*.py
```

Prerequisites: **Python 3.10+**, [Claude Agent SDK (Python)](https://docs.anthropic.com/en/docs/agent-sdk/python) for `demo.py` live runs.
