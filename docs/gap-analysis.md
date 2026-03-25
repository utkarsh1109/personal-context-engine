# Gap analysis: memory SDKs vs personal assistants

Stated plainly:

- **Existing memory SDKs** are strong at **memory persistence and retrieval**.
- **Personal assistants** need richer requirements that are easy to under-specify if you only “store and search.”

## Gaps this project addresses

1. **Richer memory types** — Profile facts, open tasks, episodic events, and short-lived **working** context behave differently at retrieval time. Flat storage makes it harder to apply the right boosts, caps, and policies per type.

2. **Explicit write policies** — Not every user message should become a memory. Assistants need rules to **ignore** filler, thanks, and one-off noise while **keeping** preferences, commitments, corrections, and tasks.

3. **Conflict resolution** — Users change their minds. Keeping every historical sentence as equally valid produces **contradictory prompts**. Assistants need **supersession** (or equivalent) so newer grounded facts replace outdated ones in retrieval and injection.

4. **Active task continuity** — Beyond static facts, assistants must track **unfinished work**: reminders, follow-ups, deadlines. These deserve higher salience in storage metadata and ranking.

5. **Prompt-budget-aware context assembly** — Even with good search, the model should receive only a **small, structured** slice of memory on each turn. Unbounded injection causes confusion and **context rot**.

6. **Sensitivity-aware retrieval** — Some memories are more sensitive than others. A simple sensitivity label enables lower retrieval priority, stricter handling, or future user-gated policies.

This implementation is a **minimal, inspectable** Python layer that sits **beside** the Claude Agent SDK rather than replacing a hosted memory product.
