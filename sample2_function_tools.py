"""
Sample 2 - Attaching Function Tools to an Agent

Demonstrates how to define Python functions as tools and attach them to an
agent so the LLM can invoke them during a conversation:

  1. Define plain Python functions with type-annotated parameters and docstrings
     (the framework uses the annotations + docstrings to generate the tool schema).
  2. Pass the functions to the Agent via the `tools=` parameter.
  3. The agent automatically calls the tools when the user's query requires them.

This sample defines three tools:
  - get_weather   – returns mock weather data for a location
  - calculate     – evaluates a simple arithmetic expression
  - get_time      – returns the current UTC time

Usage:
  1. Copy .env.template to .env and fill in your values.
  2. Run:  python sample2_function_tools.py
"""

import asyncio
import os
from datetime import datetime, timezone
from typing import Annotated

from dotenv import load_dotenv

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential


# ── Tool definitions ───────────────────────────────────────────────
# Each tool is a regular Python function.  The framework reads the
# function signature (Annotated types) and docstring to build the
# JSON schema that the LLM sees.

def get_weather(
    location: Annotated[str, "City or region to look up, e.g. 'Seattle'."],
) -> str:
    """Get the current weather for a given location (mock data)."""
    # In production you would call a real weather API.
    import random
    conditions = ["sunny", "partly cloudy", "rainy", "windy", "snowy"]
    temp = random.randint(-5, 35)
    cond = random.choice(conditions)
    return f"Weather in {location}: {cond}, {temp}°C"


def calculate(
    expression: Annotated[str, "A simple arithmetic expression, e.g. '2 + 3 * 4'."],
) -> str:
    """Evaluate a simple arithmetic expression and return the result."""
    # Only allow safe characters for arithmetic
    allowed = set("0123456789+-*/.() ")
    if not all(ch in allowed for ch in expression):
        return "Error: only digits and +, -, *, /, (, ) are allowed."
    try:
        result = eval(expression)  # safe: input is restricted to digits/operators  # noqa: S307
        return f"{expression} = {result}"
    except Exception as exc:
        return f"Error evaluating expression: {exc}"


def get_time() -> str:
    """Return the current date and time in UTC."""
    now = datetime.now(timezone.utc)
    return f"Current UTC time: {now.strftime('%Y-%m-%d %H:%M:%S')}"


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

    # ── Attach tools via the `tools` parameter ────────────────────
    async with Agent(
        client=client,
        name="ToolAgent",
        instructions=(
            "You are a helpful assistant with access to weather, calculator, "
            "and time tools. Use them when the user asks a relevant question."
        ),
        tools=[get_weather, calculate, get_time],
    ) as agent:
        print(f"Agent '{agent.name}' ready with tools: get_weather, calculate, get_time\n")

        session = agent.create_session()
        query = "What is the weather in London and what is 99 / 3?"

        print(f"User: {query}")
        print("Agent: ", end="", flush=True)
        stream = agent.run(query, session=session, stream=True)
        async for chunk in stream:
            if chunk.text:
                print(chunk.text, end="", flush=True)
        print("\n")
        await stream.get_final_response()

    print("Done – agent context closed, resources released.")


if __name__ == "__main__":
    asyncio.run(main())
