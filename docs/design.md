# Design

I designed this project around the idea that **memory persistence** and **prompt context** are **separate concerns**.

A personal assistant may accumulate hundreds of memory rows over time, but only a handful should influence the next completion. Storing everything is easy; **governing** what is written, what is retired, and what is injected is the harder problem. In one sentence: a personal assistant needs **memory governance**—typed memories, selective writeback, conflict resolution, active task tracking, and **prompt-budget-aware** context injection.

## Separation of responsibilities

- **memory_models / memory_store** — Canonical records and durable storage (SQLite for zero-setup demos).
- **write_policy** — Decides whether a turn produces new rows and whether a new profile row **supersedes** an older one in the same domain.
- **retriever** — Scores candidates using relevance, recency, type priors, confidence, and penalties (expired, superseded, sensitivity).
- **context_builder** — Converts ranked rows into a **fixed outline** (profile / tasks / episodic) with **hard caps** per section so the hook payload stays small and predictable.
- **claude_adapter** — Integrates with the SDK: **UserPromptSubmit** supplies `additionalContext`; after the model finishes, the adapter aggregates assistant text from `receive_response()` and runs writeback. The Python **Stop** hook payload is not relied on for transcript content, so writeback stays deterministic and testable.

## Tradeoffs

- **Retrieval** uses keyword overlap rather than embeddings to keep the take-home self-contained and easy to audit. A production system could swap the candidate generator for a vector index while keeping ranking and context assembly.
- **Extraction** uses heuristics so unit tests do not require API calls. A production path could add an LLM structured-extraction step behind the same interfaces.

## Intended outcome

For each user message, the agent receives a short, labeled memory block that improves answers **without** replacing the SDK’s own session transcript or tools. Long-term preferences and tasks survive process restarts via SQLite, and contradictions are handled through explicit **superseded** status.
