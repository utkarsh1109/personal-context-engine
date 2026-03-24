# Personal Context Engine

A small Python library that adds **memory governance** for personal-assistant agents using Anthropic’s **Claude Agent SDK**: typed long-term memory in SQLite, selective writeback, conflict supersession, ranked retrieval, and a **prompt-budget-aware** context block injected on each user turn.

## Problem

General-purpose memory SDKs are strong at **persisting and searching** conversational memory. A **personal assistant** also needs:

- Explicit **memory types** (profile, tasks, episodic, working) instead of a flat bag of facts.
- A **write policy** so chit-chat does not pollute storage.
- **Conflict handling** when the user corrects earlier facts (for example diet preferences).
- **Task continuity** for open reminders and follow-ups.
- **Context curation**: only a small, relevant slice should reach the model on each turn (avoid context rot).

This project implements that layer and plugs it into the Agent SDK via a `UserPromptSubmit` hook (`additionalContext`) plus **post-turn writeback** after `receive_response()`.

## Solution

- **Typed records** (`MemoryKind`, sensitivity, confidence, expiry, `supersedes` / `status`).
- **SQLite** store (`memory_store.py`) with search, profile/task helpers, and `supersede_memory`.
- **Retriever** (`retriever.py`): keyword relevance, recency, kind and confidence bonuses, penalties for superseded/expired/high-sensitivity items.
- **Context builder** (`context_builder.py`): turns ranked hits into a short structured block (profile / active tasks / recent events) with per-section caps.
- **Write policy** (`write_policy.py`): heuristics for what to store or ignore; **profile conflict** detection with supersession.
- **Claude adapter** (`claude_adapter.py`): `PersonalContextBridge` + `claude_options_with_personal_context()` + `run_agent_turn()`.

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

**Flow:** user message → retrieve/rank → format context packet → hook injects `additionalContext` → model replies → assistant text is scanned → candidates saved or supersede older rows.

## Demo

Prerequisites: Python 3.10+, dependencies installed, and a working **Claude / Anthropic** setup for the Agent SDK (see [Agent SDK Python docs](https://docs.anthropic.com/en/docs/agent-sdk/python)).

```bash
pip install -r requirements.txt
copy .env.example .env   # add credentials as required by your Anthropic setup
python src/demo.py
```

**Offline / CI-friendly** run (memory + SQLite + context only, no live Claude):

```bash
python src/demo.py --dry-run
```

**Tests:**

```bash
python -m pytest
```

Environment variables (optional):

| Variable | Purpose |
|----------|---------|
| `PERSONAL_CONTEXT_DB_PATH` | SQLite file path (default: `./data/memories.db`) |
| `PERSONAL_CONTEXT_DEMO_DB` | Demo DB path override |

## Why this is different from Mem0 / Supermemory

Mem0 and Supermemory are solid foundations for **persistent memory and retrieval** in AI products. This repository narrows the scope to **personal-assistant context governance**: separating memory types, enforcing a **write policy**, **superseding** stale facts, boosting **active tasks**, and assembling a **small, structured** `additionalContext` block for each turn instead of dumping full history or unbounded retrieval results. It is meant to complement those systems, not replace their broader product features.

Further reading: [docs/research.md](docs/research.md), [docs/gap-analysis.md](docs/gap-analysis.md), [docs/design.md](docs/design.md).
