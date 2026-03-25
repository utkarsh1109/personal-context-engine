from __future__ import annotations

from typing import Any

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, TextBlock

from context_builder import build_context_packet
from memory_store import MemoryStore
from write_policy import extract_candidate_memories, resolve_conflicts


class PersonalContextBridge:
    """recall.ai: wires memory retrieval (UserPromptSubmit hook) and post-turn writeback."""

    def __init__(self, store: MemoryStore, user_id: str) -> None:
        self.store = store
        self.user_id = user_id
        self._last_user_text = ""
        self._last_context_block: str | None = None

    def set_user_message_for_context(self, text: str) -> None:
        """For dry runs or tests: set the user message as if submit hook ran."""
        self._last_user_text = text

    def last_injected_context(self) -> str | None:
        return self._last_context_block

    async def on_user_prompt_submit(
        self,
        input_data: dict[str, Any],
        tool_use_id: str | None,
        context: Any,
    ) -> dict[str, Any]:
        prompt = input_data.get("prompt", "") or ""
        self._last_user_text = prompt
        packet = build_context_packet(self.store, self.user_id, prompt)
        block = packet.to_additional_context()
        self._last_context_block = block
        return {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": block,
            }
        }

    def persist_turn(self, assistant_text: str) -> None:
        user = self._last_user_text
        for cand in extract_candidate_memories(user, assistant_text, self.user_id):
            existing = self.store.list_active_for_user(self.user_id)
            res = resolve_conflicts(cand, existing)
            saved = self.store.put_memory(res.to_save)
            for old_id in res.supersede_ids:
                self.store.supersede_memory(old_id, saved.id)


def claude_options_with_personal_context(
    bridge: PersonalContextBridge,
    *,
    system_prompt: str | None = None,
    extra_options: dict[str, Any] | None = None,
) -> ClaudeAgentOptions:
    from claude_agent_sdk import HookMatcher

    hooks = {
        "UserPromptSubmit": [
            HookMatcher(hooks=[bridge.on_user_prompt_submit]),
        ],
    }
    kwargs: dict[str, Any] = {"hooks": hooks}
    if system_prompt is not None:
        kwargs["system_prompt"] = system_prompt
    if extra_options:
        kwargs.update(extra_options)
    return ClaudeAgentOptions(**kwargs)


async def run_agent_turn(
    client: Any,
    bridge: PersonalContextBridge,
    user_message: str,
) -> str:
    """Send one user message, collect assistant text, then write back memories."""
    await client.query(user_message)
    parts: list[str] = []
    async for message in client.receive_response():
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    parts.append(block.text)
    assistant_text = "\n".join(parts)
    bridge.persist_turn(assistant_text)
    return assistant_text
