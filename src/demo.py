"""
Five-turn demo from the take-home spec (half marathon / vegetarian / meal plan / gels / restart).

Run from repo root:
  python src/demo.py
  python src/demo.py --dry-run   # no Claude; exercises SQLite + context + write policy

Requires Anthropic/Claude credentials for live mode (see README).
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

# Ensure src on path when executed as `python src/demo.py`
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from dotenv import load_dotenv

load_dotenv(_ROOT / ".env")


USER_ID = "demo_user"


def _configure_db_path() -> str:
    db = os.environ.get("PERSONAL_CONTEXT_DEMO_DB") or str(_ROOT / "data" / "demo_memories.db")
    os.environ["PERSONAL_CONTEXT_DB_PATH"] = db
    return db


async def run_live_demo(db_path: str) -> None:
    from claude_agent_sdk import ClaudeSDKClient

    from claude_adapter import PersonalContextBridge, claude_options_with_personal_context, run_agent_turn
    from memory_store import MemoryStore, init_db

    init_db(db_path)
    store = MemoryStore(db_path)
    bridge = PersonalContextBridge(store, USER_ID)
    options = claude_options_with_personal_context(
        bridge,
        system_prompt=(
            "You are a concise, friendly personal assistant. "
            "Use the injected personal context when relevant."
        ),
    )

    turns = [
        "I'm training for a half marathon and I prefer vegetarian meals.",
        "Can you suggest a meal plan for tomorrow?",
        "Also remind me to buy electrolyte gels this weekend.",
    ]

    print(f"Using database: {db_path}\n")

    async with ClaudeSDKClient(options=options) as client:
        for i, msg in enumerate(turns, 1):
            print(f"--- Turn {i} ---\nUser: {msg}\n")
            reply = await run_agent_turn(client, bridge, msg)
            ctx = bridge.last_injected_context() or ""
            print("Injected context block (first 800 chars):\n", ctx[:800], "\n")
            print(f"Assistant:\n{reply[:1200]}\n")

    print("--- Simulating app restart (new client, same DB) ---\n")
    store2 = MemoryStore(db_path)
    bridge2 = PersonalContextBridge(store2, USER_ID)
    options2 = claude_options_with_personal_context(
        bridge2,
        system_prompt=(
            "You are a concise, friendly personal assistant. "
            "Use the injected personal context when relevant."
        ),
    )

    async with ClaudeSDKClient(options=options2) as client:
        msg = "What should I eat before my long run?"
        print(f"--- Turn 5 (after restart) ---\nUser: {msg}\n")
        reply = await run_agent_turn(client, bridge2, msg)
        ctx = bridge2.last_injected_context() or ""
        print("Injected context block:\n", ctx, "\n")
        print(f"Assistant:\n{reply[:1200]}\n")


def run_dry_run_demo(db_path: str) -> None:
    from context_builder import build_context_packet
    from memory_store import MemoryStore, init_db
    from claude_adapter import PersonalContextBridge

    init_db(db_path)
    store = MemoryStore(db_path)
    bridge = PersonalContextBridge(store, USER_ID)

    turns: list[tuple[str, str]] = [
        (
            "I'm training for a half marathon and I prefer vegetarian meals.",
            "Great — I'll remember you're training for a half marathon and prefer vegetarian meals.",
        ),
        (
            "Can you suggest a meal plan for tomorrow?",
            "Here's a simple vegetarian plan for tomorrow focusing on carbs and protein.",
        ),
        (
            "Also remind me to buy electrolyte gels this weekend.",
            "I'll remind you to buy electrolyte gels this weekend.",
        ),
    ]

    print(f"DRY RUN - database: {db_path}\n")

    for i, (user_msg, fake_assistant) in enumerate(turns, 1):
        print(f"--- Turn {i} ---\nUser: {user_msg}\n")
        bridge.set_user_message_for_context(user_msg)
        packet = build_context_packet(store, USER_ID, user_msg)
        bridge._last_context_block = packet.to_additional_context()
        print("Context packet:\n", bridge.last_injected_context(), "\n")
        bridge.persist_turn(fake_assistant)

    print("--- Simulating restart ---\n")
    store2 = MemoryStore(db_path)
    bridge2 = PersonalContextBridge(store2, USER_ID)
    user_msg = "What should I eat before my long run?"
    bridge2.set_user_message_for_context(user_msg)
    packet = build_context_packet(store2, USER_ID, user_msg)
    print(f"--- Turn 5 ---\nUser: {user_msg}\n")
    print("Context packet:\n", packet.to_additional_context(), "\n")
    print("Stored memories (active):")
    for m in store2.list_active_for_user(USER_ID):
        print(f"  [{m.kind.value}] {m.content[:100]}...")


async def main() -> None:
    parser = argparse.ArgumentParser(description="recall.ai demo (memory + Claude Agent SDK)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without Claude Agent SDK calls (memory + context only)",
    )
    args = parser.parse_args()
    db_path = _configure_db_path()

    if args.dry_run:
        run_dry_run_demo(db_path)
    else:
        await run_live_demo(db_path)


if __name__ == "__main__":
    asyncio.run(main())
