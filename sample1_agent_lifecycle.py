"""
Sample 1 - Agent Lifecycle

Demonstrates the four lifecycle phases of an agent:

  1. Create   – Define the agent with a client, name, and instructions
  2. Execute  – Activate the agent (non-streaming and streaming)
  3. Monitor  – Observe token usage from the agent response
  4. Delete   – Exit the async context manager (resource cleanup)

Usage:
  1. Copy .env.template to .env and fill in your values.
  2. Run:  python sample1_agent_lifecycle.py
"""

import asyncio
import os

from dotenv import load_dotenv

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential


# ── helpers ────────────────────────────────────────────────────────
def section(title: str) -> None:
    """Print a section header."""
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

    # ── Phase 1: CREATE ────────────────────────────────────────────
    section("Phase 1 – CREATE: Define the agent")
    credential = DefaultAzureCredential()
    client = FoundryChatClient(
        project_endpoint=project_endpoint,
        model=model,
        credential=credential,
    )
    async with Agent(
        client=client,
        name="LifecycleAgent",
        instructions="You are a helpful assistant. Keep every answer to 2-3 sentences maximum. Be direct and concise.",
    ) as agent:
        print(f"Agent '{agent.name}' created with client -> {project_endpoint}")

        # ── Phase 2: EXECUTE ───────────────────────────────────────
        section("Phase 2 – EXECUTE: Run the agent (non-streaming)")
        result = await agent.run("What are three benefits of AI agents?")
        print(f"Agent: {result.text}")

        section("Phase 2b – EXECUTE: Run the agent (streaming)")
        print("Agent: ", end="", flush=True)
        stream = agent.run("What makes streaming useful in chat applications?", stream=True)
        async for chunk in stream:
            if chunk.text:
                print(chunk.text, end="", flush=True)
        print()
        final = await stream.get_final_response()

        # ── Phase 3: MONITOR ──────────────────────────────────────
        section("Phase 3 – MONITOR: Inspect token usage")
        if final.usage_details:
            print(f"  Input tokens:  {final.usage_details.get('input_token_count', 'N/A')}")
            print(f"  Output tokens: {final.usage_details.get('output_token_count', 'N/A')}")
            print(f"  Total tokens:  {final.usage_details.get('total_token_count', 'N/A')}")
        else:
            print("  (No usage details available for this response)")

    # ── Phase 4: DELETE ────────────────────────────────────────────
    section("Phase 4 – DELETE: Agent context exited")
    print("The agent has been torn down. All resources are released.")


if __name__ == "__main__":
    asyncio.run(main())
