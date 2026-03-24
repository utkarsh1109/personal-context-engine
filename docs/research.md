# Research notes

## Claude Agent SDK (Python)

Anthropic’s **Claude Agent SDK** exposes the same agent loop, tool execution, sessions, and **hooks** used in Claude Code–style workflows. In Python, `ClaudeSDKClient` keeps a conversation across turns; `ClaudeAgentOptions` accepts `hooks` keyed by event type (for example `UserPromptSubmit`). Hook callbacks can return `hookSpecificOutput` such as `additionalContext` on user submit, which is how this project injects a curated memory block without rebuilding the whole agent stack.

Reference: [Agent SDK reference - Python](https://docs.anthropic.com/en/docs/agent-sdk/python).

## Mem0

Mem0 markets a **memory engine** for AI applications: contextual memory creation, layered scopes (for example user vs session), customizable extraction/retrieval, and criteria-based recall. It is a strong fit when the primary need is durable conversational memory with flexible retrieval policies.

## Supermemory

Supermemory positions itself as **short-term and long-term** memory infrastructure for agents: user profiles, retrieval, graph-style relationships, extractors, and connectors. The emphasis is on scalable context infrastructure across tools and data sources.

## Anthropic “context engineering”

Anthropic’s guidance frames **context engineering** as the discipline of choosing what goes into the model’s **limited context window** for the next step. More context is not automatically better; irrelevant or stale context hurts reliability. That motivates a separate **context packet** step after retrieval: rank, cap, and format, rather than pasting everything that matched a search.
