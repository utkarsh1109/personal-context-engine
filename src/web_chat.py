"""One chat turn for the web UI: build memory context, call Claude or simulate, then write back."""

from __future__ import annotations

import os
from dataclasses import dataclass

from claude_adapter import PersonalContextBridge
from context_builder import build_context_packet
from memory_store import MemoryStore
from query_intent import infer_injection_focus

BASE_SYSTEM = """You are recall.ai: a compact personal copilot with clear, lightly dry, no-filler responses.
Use the "Personal context" section whenever it changes your answer. Prefer short paragraphs; use bullets for steps.
Address the user naturally; use a name only if it appears in context."""

def _simulated_assistant_reply(user_message: str) -> str:
    preview = user_message.strip().replace("\n", " ")
    if len(preview) > 120:
        preview = preview[:117] + "..."
    return (
        f"Acknowledged. I’ve registered: “{preview}”\n\n"
        "[Simulated — no ANTHROPIC_API_KEY in .env] "
        "I’m not calling the model this turn, but retrieval and writeback still ran. "
        "The **Injected this turn** panel shows what would have reached me. "
        "Add your API key to .env when you want full replies."
    )


@dataclass
class ChatTurnResult:
    assistant: str
    injected_context: str
    mode: str


def _anthropic_reply(user_message: str, injected_context: str) -> str:
    from anthropic import Anthropic

    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    system = f"{BASE_SYSTEM}\n\n{injected_context}"
    msg = client.messages.create(
        model=model,
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )
    parts: list[str] = []
    for block in msg.content:
        if block.type == "text":
            parts.append(block.text)
    return "\n".join(parts) if parts else "(no text in response)"


def run_chat_turn(store: MemoryStore, user_id: str, user_message: str) -> ChatTurnResult:
    text = user_message.strip()
    bridge = PersonalContextBridge(store, user_id)
    bridge.set_user_message_for_context(text)
    focus = infer_injection_focus(text)
    packet = build_context_packet(store, user_id, text, focus_kinds=focus)
    injected = packet.to_additional_context()

    key = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if key:
        os.environ["ANTHROPIC_API_KEY"] = key
        try:
            assistant = _anthropic_reply(text, injected)
        except Exception as e:
            return ChatTurnResult(
                assistant=f"Claude API error: {e}",
                injected_context=injected,
                mode="error",
            )
        bridge.persist_turn(assistant)
        return ChatTurnResult(assistant=assistant, injected_context=injected, mode="live")

    assistant = _simulated_assistant_reply(text)
    bridge.persist_turn(assistant)
    return ChatTurnResult(assistant=assistant, injected_context=injected, mode="simulated")
