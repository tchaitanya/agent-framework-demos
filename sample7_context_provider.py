"""
Sample 6 - Pluggable Memory with Context Providers (Extensibility)

Demonstrates the ContextProvider extension point that gives agents dynamic,
pluggable memory:

  1. Define a custom ContextProvider by subclassing ContextProvider
  2. Implement before_run() to inject context and after_run() to extract info
  3. State is persisted across turns via session.state
  4. Attach providers via the `context_providers=` parameter on the Agent

This sample creates a UserPreferenceProvider that:
  - Extracts user preferences (favourite colour, hobby) from conversation
  - Injects those preferences as instructions on subsequent turns
  - Persists across the session without an external database

Usage:
  1. Copy .env.template to .env and fill in your values.
  2. Run:  python sample6_context_provider.py
"""

import asyncio
import os
from typing import Any

from dotenv import load_dotenv

from agent_framework import Agent, AgentSession, ContextProvider, SessionContext
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential


# ── Custom ContextProvider ─────────────────────────────────────────
class UserPreferenceProvider(ContextProvider):
    """Extracts and remembers user preferences across conversation turns."""

    DEFAULT_SOURCE_ID = "user_preferences"

    def __init__(self):
        super().__init__(self.DEFAULT_SOURCE_ID)

    async def before_run(
        self,
        *,
        agent: Any,
        session: AgentSession | None,
        context: SessionContext,
        state: dict[str, Any],
    ) -> None:
        """Inject known preferences into the agent's instructions."""
        state.setdefault("preferences", {})
        prefs = state["preferences"]

        if prefs:
            pref_lines = [f"- {k}: {v}" for k, v in prefs.items()]
            context.extend_instructions(
                self.source_id,
                "Known user preferences:\n" + "\n".join(pref_lines)
                + "\nUse these to personalise your responses.",
            )
        else:
            context.extend_instructions(
                self.source_id,
                "You don't know the user's preferences yet. "
                "If they share any (favourite colour, hobby, etc.), acknowledge them.",
            )

    async def after_run(
        self,
        *,
        agent: Any,
        session: AgentSession | None,
        context: SessionContext,
        state: dict[str, Any],
    ) -> None:
        """Extract preferences from user messages after each turn."""
        state.setdefault("preferences", {})

        for msg in context.get_messages(include_input=True, include_response=False):
            text = msg.text if hasattr(msg, "text") else ""
            if not isinstance(text, str):
                continue
            lower = text.lower()
            # Simple keyword extraction for demo purposes
            if "favourite colour" in lower or "favorite color" in lower:
                # Grab the last word as the colour
                colour = lower.split("is")[-1].strip().rstrip(".!").split()[-1]
                state["preferences"]["favourite_colour"] = colour.capitalize()
            if "hobby" in lower or "hobbies" in lower:
                hobby = lower.split("is")[-1].strip().rstrip(".!").split(",")[0]
                state["preferences"]["hobby"] = hobby.strip().capitalize()


# ── helpers ────────────────────────────────────────────────────────
def section(title: str) -> None:
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")


# ── main ───────────────────────────────────────────────────────────
async def main() -> None:
    load_dotenv(override=False)

    project_endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
    model = os.getenv("FOUNDRY_MODEL_DEPLOYMENT_NAME")

    if not project_endpoint or not model:
        print("ERROR: Set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL_DEPLOYMENT_NAME in .env")
        return

    credential = DefaultAzureCredential()
    client = FoundryChatClient(
        project_endpoint=project_endpoint,
        model=model,
        credential=credential,
    )

    # ── Create agent with the custom context provider ─────────────
    pref_provider = UserPreferenceProvider()

    async with Agent(
        client=client,
        name="MemoryAgent",
        instructions="You are a friendly assistant. Personalise your answers using what you know about the user.",
        context_providers=[pref_provider],
    ) as agent:

        session = agent.create_session()

        # ── Turn 1: No preferences known yet
        section("Turn 1 – No preferences known")
        msg = "Hi there! Recommend me something fun to do this weekend."
        print(f"User: {msg}")
        result = await agent.run(msg, session=session)
        print(f"Agent: {result}")

        # ── Turn 2: User shares a preference
        section("Turn 2 – User shares preference")
        msg = "My favourite colour is blue and my hobby is painting."
        print(f"User: {msg}")
        result = await agent.run(msg, session=session)
        print(f"Agent: {result}")

        # ── Turn 3: Agent uses stored preferences
        section("Turn 3 – Agent uses stored preferences")
        msg = "What gift would you suggest for someone like me?"
        print(f"User: {msg}")
        result = await agent.run(msg, session=session)
        print(f"Agent: {result}")

        # ── Inspect session state
        section("Session State Dump")
        provider_state = session.state.get(UserPreferenceProvider.DEFAULT_SOURCE_ID, {})
        prefs = provider_state.get("preferences", {})
        if prefs:
            for k, v in prefs.items():
                print(f"  {k}: {v}")
        else:
            print("  (no preferences captured)")

    section("Summary")
    print("ContextProviders give agents pluggable memory.")
    print("before_run() injects context, after_run() extracts info,")
    print("and session.state persists it across turns.")


if __name__ == "__main__":
    asyncio.run(main())
