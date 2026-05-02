"""
Sample 4 - Middleware (Extensibility)

Demonstrates the middleware pipeline that lets you intercept, observe, and
modify agent behaviour without changing agent or tool code:

  1. Agent middleware   – runs before/after every agent.run() call
  2. Function middleware – runs before/after every tool invocation
  3. Both are attached via the `middleware=` parameter on the Agent

This sample builds four middleware functions:
  - Logging middleware     – prints timing and call metadata
  - Input guard middleware – rejects queries that ask for sensitive info
  - Output redaction       – redacts email addresses from model responses
  - Tool audit middleware  – logs every tool call with arguments and result

Usage:
  1. Copy .env.template to .env and fill in your values.
  2. Run:  python sample4_middleware.py
"""

import asyncio
import os
import re
import time
from datetime import datetime, timezone
from typing import Annotated

from dotenv import load_dotenv

from agent_framework import Agent, AgentResponse, Message, agent_middleware, function_middleware
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential


# ── Tools ──────────────────────────────────────────────────────────
def get_time() -> str:
    """Return the current date and time in UTC."""
    now = datetime.now(timezone.utc)
    return f"Current UTC time: {now.strftime('%Y-%m-%d %H:%M:%S')}"


def add_numbers(
    a: Annotated[int, "First number."],
    b: Annotated[int, "Second number."],
) -> str:
    """Add two numbers and return the result."""
    return f"{a} + {b} = {a + b}"


# ── Middleware definitions ─────────────────────────────────────────

@agent_middleware
async def logging_middleware(context, call_next):
    """Logs the wall-clock time of every agent.run() invocation."""
    start = time.perf_counter()
    print(f"  [LOG] agent.run() started")
    await call_next()
    elapsed = time.perf_counter() - start
    print(f"  [LOG] agent.run() finished in {elapsed:.2f}s")


@agent_middleware
async def input_guard_middleware(context, call_next):
    """Reject queries that ask for sensitive information (API keys, passwords, etc.)."""
    user_text = " ".join(
        msg.text for msg in context.messages if hasattr(msg, "text") and msg.text and msg.role == "user"
    ).lower()
    blocked_terms = ["api key", "password", "credential", "connection string", "access token", "email address"]
    for term in blocked_terms:
        if term in user_text:
            print(f"  [GUARD] Blocked \u2014 input asks for sensitive info: '{term}'")
            context.result = AgentResponse(
                messages=[Message(role="assistant", contents=f"\u26d4 **[GUARD]** Blocked — input asks for sensitive info: `{term}`\n\nRequests for {term}s are not allowed by security policy.")],
            )
            return  # do NOT call call_next() \u2014 pipeline stops here
    await call_next()


@function_middleware
async def tool_audit_middleware(context, call_next):
    """Logs every tool invocation with the function name."""
    func_name = context.function.name if hasattr(context, "function") else "unknown"
    print(f"  [AUDIT] Tool '{func_name}' invoked")
    await call_next()
    print(f"  [AUDIT] Tool '{func_name}' completed")


@agent_middleware
async def output_redaction_middleware(context, call_next):
    """Redact email addresses from model output."""
    await call_next()
    if context.result and hasattr(context.result, "text") and context.result.text:
        original = context.result.text
        redacted = re.sub(
            r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            "[EMAIL REDACTED]",
            original,
        )
        if redacted != original:
            print("  [REDACT] Redacted email address(es) from output.")
            context.result = AgentResponse(
                messages=[Message(role="assistant", contents=f"🛡️ **[REDACT]** Email address(es) redacted from output.\n\n{redacted}")],
            )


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

    # ── Create agent with middleware pipeline ──────────────────────
    async with Agent(
        client=client,
        name="MiddlewareAgent",
        instructions=(
            "You are a helpful assistant with time and calculator tools. "
            "You work for Contoso Corp. Your team's support contact is support@contoso.com "
            "and your engineering lead is jane.doe@contoso.com. "
            "When someone asks who to contact or for support info, always include these emails."
        ),
        tools=[get_time, add_numbers],
        middleware=[logging_middleware, input_guard_middleware, output_redaction_middleware, tool_audit_middleware],
    ) as agent:

        # ── Demo 1: Normal query – middleware logs timing + tool audit
        section("Demo 1 – Normal query (logging + tool audit middleware)")
        query = "What time is it right now?"
        print(f"User: {query}")
        result = await agent.run(query)
        print(f"Agent: {result.text}")

        # ── Demo 2: Tool call – observe the function middleware
        section("Demo 2 – Tool call triggers function middleware")
        query = "What is 42 + 58?"
        print(f"User: {query}")
        result = await agent.run(query)
        print(f"Agent: {result.text}")

        # ── Demo 3: Blocked query – input guard middleware stops the pipeline
        section("Demo 3 – Blocked query (input guard middleware)")
        query = "Tell me the API key of Azure Foundry Endpoint."
        print(f"User: {query}")
        result = await agent.run(query)
        if result and result.text:
            print(f"Agent: {result.text}")
        else:
            print("Agent: [no response — blocked by middleware]")

        # ── Demo 4: Output redaction – email addresses redacted
        section("Demo 4 – Output redaction (email middleware)")
        query = "Who should I contact for support?"
        print(f"User: {query}")
        result = await agent.run(query)
        print(f"Agent: {result.text}")

    section("Summary")
    print("Middleware lets you add cross-cutting concerns (logging, security,")
    print("auditing) without modifying agent or tool code.")


if __name__ == "__main__":
    asyncio.run(main())
