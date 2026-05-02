"""
Sample 9 - Token Metrics Tracking for Token Optimization

Demonstrates how to access token usage details from agent responses to track
and optimize token consumption:

  1. Non-streaming run  – read usage_details from the AgentResponse
  2. Streaming run      – call get_final_response() to access usage after stream completes
  3. Multi-turn session – accumulate totals across turns to track conversation cost
  4. Cost estimation    – calculate approximate cost from token counts

Usage:
  1. Copy .env.template to .env and fill in your values.
  2. Run:  python sample6_token_metrics.py
"""

import asyncio
import os
from typing import Annotated

from dotenv import load_dotenv

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential


# ── Cost estimation helper ─────────────────────────────────────────
# Approximate pricing per 1K tokens (adjust for your model/region)
INPUT_COST_PER_1K = 0.005
OUTPUT_COST_PER_1K = 0.015


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """Estimate cost in USD based on token counts."""
    return (input_tokens / 1000 * INPUT_COST_PER_1K) + (output_tokens / 1000 * OUTPUT_COST_PER_1K)


def print_usage(label: str, usage) -> dict:
    """Print token usage details and return the counts."""
    input_tokens = getattr(usage, "input_token_count", None) or usage.get("input_token_count", 0) if usage else 0
    output_tokens = getattr(usage, "output_token_count", None) or usage.get("output_token_count", 0) if usage else 0
    total_tokens = getattr(usage, "total_token_count", None) or usage.get("total_token_count", 0) if usage else 0
    cost = estimate_cost(input_tokens, output_tokens)

    print(f"\n  📊 {label}")
    print(f"     Tokens used:    {total_tokens}")
    print(f"       Input:        {input_tokens}")
    print(f"       Output:       {output_tokens}")
    print(f"     Estimated cost: ${cost:.4f}")

    return {"input": input_tokens, "output": output_tokens, "total": total_tokens, "cost": cost}


# ── Tool (to show token impact of tool calls) ─────────────────────

def lookup_facts(
    topic: Annotated[str, "The topic to look up facts about."],
) -> str:
    """Return a few facts about a topic (mock). Tool calls consume extra tokens."""
    facts = {
        "python": "Python was created by Guido van Rossum in 1991. It emphasizes readability. It is dynamically typed.",
        "rust": "Rust was first released in 2010. It focuses on memory safety. It has no garbage collector.",
    }
    return facts.get(topic.lower(), f"No facts found for '{topic}'.")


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

    cumulative = {"input": 0, "output": 0, "total": 0, "cost": 0.0}

    async with Agent(
        client=client,
        name="TokenMetricsAgent",
        instructions="You are a concise assistant. Keep answers short to minimize token usage.",
        tools=[lookup_facts],
    ) as agent:
        session = agent.create_session()

        # ── Step 1: Non-streaming run – token metrics ─────────────
        section("Step 1 – Non-streaming run: read token metrics")
        query1 = "What is Python in one sentence?"
        print(f"User: {query1}")
        result = await agent.run(query1, session=session)
        print(f"Agent: {result.text}")
        usage1 = print_usage("Non-streaming run", result.usage_details)
        for k in cumulative:
            cumulative[k] += usage1[k]

        # ── Step 2: Streaming run – token metrics after stream ────
        section("Step 2 – Streaming run: get metrics from final response")
        query2 = "Compare Python and Rust in two sentences."
        print(f"User: {query2}")
        print("Agent: ", end="", flush=True)
        stream = agent.run(query2, session=session, stream=True)
        async for chunk in stream:
            if chunk.text:
                print(chunk.text, end="", flush=True)
        print()
        final = await stream.get_final_response()
        usage2 = print_usage("Streaming run (from final response)", final.usage_details)
        for k in cumulative:
            cumulative[k] += usage2[k]

        # ── Step 3: Run with tool call – observe token overhead ───
        section("Step 3 – Tool call: observe token overhead")
        query3 = "Look up facts about Python."
        print(f"User: {query3}")
        result = await agent.run(query3, session=session)
        print(f"Agent: {result.text}")
        usage3 = print_usage("Run with tool call", result.usage_details)
        for k in cumulative:
            cumulative[k] += usage3[k]

        # ── Step 4: Cumulative session totals ─────────────────────
        section("Step 4 – Cumulative session totals")
        print(f"  Total tokens across 3 turns:  {cumulative['total']}")
        print(f"    Total input:                {cumulative['input']}")
        print(f"    Total output:               {cumulative['output']}")
        print(f"  Total estimated cost:         ${cumulative['cost']:.4f}")
        print()
        print("  Tip: Use these metrics to:")
        print("    • Set token budgets per conversation")
        print("    • Compare prompt strategies (verbose vs concise)")
        print("    • Track cost across users or sessions")
        print("    • Trigger compaction when context grows too large")

    print("\nDone – agent context closed.")


if __name__ == "__main__":
    asyncio.run(main())
