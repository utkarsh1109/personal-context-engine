# Research notes

Short, direct notes for the take-home (Agent SDKs, memory products, context engineering).

## Claude Agent SDK

Anthropic’s **Claude Agent SDK** provides the **agent loop**, tool use, sessions, **hooks**, and context management used in Claude Code–style workflows—programmable in Python and TypeScript. This project uses it as the **agent runtime** instead of rebuilding those primitives.

Hooks run on lifecycle events (e.g. `UserPromptSubmit`). Callbacks can return `hookSpecificOutput` such as `additionalContext` so a custom memory layer injects a curated block before the model answers.

Reference: [Agent SDK reference — Python](https://docs.anthropic.com/en/docs/agent-sdk/python).

## Mem0

Mem0 is a **memory engine** for AI apps: contextual memory creation, **layered** memory (e.g. user vs session), customizable extraction/retrieval, and criteria-based recall. Strong fit when the goal is durable conversational memory with flexible retrieval.

## Supermemory

Supermemory emphasizes **short-term and long-term** context infrastructure for agents: profiles, retrieval, graph-style relationships, extractors, and connectors—scalable memory across tools and data sources.

## Anthropic context engineering

Anthropic frames **context engineering** as choosing the **best information** for the **next inference step** within a **limited context window**. More context is not automatically better; irrelevant or stale context hurts reliability. That motivates a dedicated **context packet** step: rank, cap, and format—rather than pasting everything that matched a search.
