# Gap analysis: memory SDKs vs personal assistants

Existing memory-oriented SDKs are strong at **persistence and retrieval**. Personal assistants running in an agent loop face a few extra requirements that are easy to under-specify:

1. **Memory types** — Profile facts, open tasks, episodic events, and short-lived working context behave differently at retrieval time. Flat storage makes it harder to apply the right boosts and caps per type.

2. **Write policy** — Not every user message should become a memory. Assistants need explicit rules (or models) to ignore filler, thanks, and one-off noise while keeping preferences, commitments, and corrections.

3. **Conflict resolution** — Users change their minds. Keeping every historical sentence as equally valid produces contradictory prompts. Assistants need **supersession** (or equivalent) so newer grounded facts replace outdated ones in retrieval and injection.

4. **Task continuity** — Beyond “facts about the user,” assistants must track **unfinished work**: reminders, drafts, follow-ups. These deserve higher salience in both storage metadata and ranking.

5. **Prompt-budget-aware assembly** — Even with good search, the model should receive only a **small, structured** slice of memory on each turn. Unbounded injection causes confusion and context rot.

6. **Sensitivity** — Some facts are more sensitive than others. Even a simple sensitivity label allows future policies (for example lower priority, stricter deletion, or user-gated recall).

This project addresses these gaps in a minimal, inspectable Python layer that sits beside the Claude Agent SDK rather than inside a hosted memory product.
