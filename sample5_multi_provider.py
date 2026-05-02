"""
Sample 4 - Multi-Provider Extensibility

Demonstrates that Agent Framework is provider-agnostic.  The same Agent code
runs unchanged across different model providers — only the client line changes.

This sample defines ONE agent with ONE tool and runs the same query against
four providers (where configured):

  1. Azure AI Foundry   → FoundryChatClient
  2. OpenAI direct      → OpenAIChatClient
  3. Local Ollama       → OllamaChatClient
  4. Anthropic          → AnthropicClient

The point:  Agent, tools, sessions, and streaming are all provider-independent.

Usage:
  1. Copy .env.template to .env and set the variables for the providers you
     want to demo.  You only need ONE provider to run the sample.
  2. Run:  python sample4_multi_provider.py
"""

import asyncio
import os
from typing import Annotated

from dotenv import load_dotenv

from agent_framework import Agent


# ── A single tool shared by every provider ─────────────────────────
def celsius_to_fahrenheit(
    celsius: Annotated[float, "Temperature in Celsius."],
) -> str:
    """Convert a temperature from Celsius to Fahrenheit."""
    fahrenheit = (celsius * 9 / 5) + 32
    return f"{celsius}°C = {fahrenheit}°F"


# ── helpers ────────────────────────────────────────────────────────
def section(title: str) -> None:
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")


async def run_with_client(client, provider_name: str) -> None:
    """Create an agent with the given client, run a query, and tear down."""
    section(f"Provider: {provider_name}")

    async with Agent(
        client=client,
        name="UnitConverterAgent",
        instructions="You are a helpful assistant. Use the celsius_to_fahrenheit tool when asked to convert temperatures.",
        tools=[celsius_to_fahrenheit],
    ) as agent:
        query = "Convert 37 degrees Celsius to Fahrenheit."
        print(f"User: {query}")
        print("Agent: ", end="", flush=True)
        async for chunk in agent.run(query, stream=True):
            if chunk.text:
                print(chunk.text, end="", flush=True)
        print()

    print(f"  ✓ {provider_name} complete — same Agent, same tool, different client.\n")


# ── main ───────────────────────────────────────────────────────────
async def main() -> None:
    load_dotenv(override=False)

    clients: list[tuple] = []

    # ── Provider 1: Azure AI Foundry ───────────────────────────────
    project_endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
    foundry_model = os.getenv("FOUNDRY_MODEL_DEPLOYMENT_NAME")
    if project_endpoint and foundry_model:
        from agent_framework.foundry import FoundryChatClient
        from azure.identity import DefaultAzureCredential

        credential = DefaultAzureCredential()
        client = FoundryChatClient(
            project_endpoint=project_endpoint,
            model=foundry_model,
            credential=credential,
        )
        clients.append((client, "Azure AI Foundry"))
    else:
        print("[skip] Azure AI Foundry – FOUNDRY_PROJECT_ENDPOINT / FOUNDRY_MODEL_DEPLOYMENT_NAME not set.")

    # ── Provider 2: OpenAI direct ──────────────────────────────────
    openai_key = os.getenv("OPENAI_API_KEY")
    openai_model = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    if openai_key:
        from agent_framework.openai import OpenAIChatClient

        client = OpenAIChatClient(
            api_key=openai_key,
            model=openai_model,
        )
        clients.append((client, "OpenAI"))
    else:
        print("[skip] OpenAI – OPENAI_API_KEY not set.")

    # ── Provider 3: Local Ollama ───────────────────────────────────
    ollama_model = os.getenv("OLLAMA_MODEL")
    if ollama_model:
        from agent_framework.ollama import OllamaChatClient

        client = OllamaChatClient(
            model=ollama_model,
            host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
        )
        clients.append((client, "Ollama (local)"))
    else:
        print("[skip] Ollama – OLLAMA_MODEL not set.")

    # ── Provider 4: Anthropic ──────────────────────────────────────
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    anthropic_model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
    if anthropic_key:
        from agent_framework.anthropic import AnthropicClient

        client = AnthropicClient(
            api_key=anthropic_key,
            model=anthropic_model,
        )
        clients.append((client, "Anthropic"))
    else:
        print("[skip] Anthropic – ANTHROPIC_API_KEY not set.")

    if not clients:
        print("\nERROR: Configure at least one provider in .env to run this sample.")
        return

    # ── Run the same agent + tool on each configured provider ──────
    section("Multi-Provider Demo")
    print(f"Configured providers: {', '.join(name for _, name in clients)}\n")
    print("The SAME Agent class + tool runs on every provider.")
    print("Only the client constructor changes.\n")

    for client, name in clients:
        await run_with_client(client, name)

    section("Summary")
    print("One Agent. One tool. Multiple providers. Zero code changes.")


if __name__ == "__main__":
    asyncio.run(main())
