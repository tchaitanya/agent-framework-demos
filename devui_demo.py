"""
DevUI Demo Launcher

Registers all demo agents into DevUI so you can interact with them through
a web chat interface with a dropdown selector.

Each agent in DevUI matches one of the standalone sample files:
  - Sample 1: Lifecycle Agent       (basic chat, multi-turn)
  - Sample 2: Function Tools Agent  (weather, calculator, time)
  - Sample 3: MCP Tools Agent       (Microsoft Learn + summarize)
  - Sample 4: Middleware Agent       (logging, input guard, output redaction, tool audit)
  - Sample 6: Token Metrics Agent   (token usage tracking for cost optimization)
  - Sample 7: Memory Agent          (pluggable context provider)
  - Sample 8: Handoff Agent         (coordinator delegates to specialist agents)

Sample 5 (multi-provider) is best demoed from the terminal because it
showcases provider swapping by changing the client constructor.

Usage:
  1. Copy .env.template to .env and fill in your values.
  2. pip install agent-framework-devui --pre
  3. Run:  python devui_demo.py
  4. Open http://localhost:8090 — select an agent from the dropdown.
"""

import logging
import os
import re
import time
from datetime import datetime, timezone
from typing import Annotated, Any

from dotenv import load_dotenv

from agent_framework import (
    Agent,
    AgentResponse,
    AgentResponseUpdate,
    AgentSession,
    Content,
    ContextProvider,
    MCPStreamableHTTPTool,
    Message,
    ResponseStream,
    SessionContext,
    agent_middleware,
    function_middleware,
)
from agent_framework.devui import serve
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential

# ── Load environment ───────────────────────────────────────────────
load_dotenv(override=False)

project_endpoint = os.environ.get("FOUNDRY_PROJECT_ENDPOINT", "")
model = os.environ.get("FOUNDRY_MODEL_DEPLOYMENT_NAME", "")

if not project_endpoint or not model:
    raise SystemExit(
        "ERROR: Set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL_DEPLOYMENT_NAME "
        "in .env before running."
    )

credential = DefaultAzureCredential()
client = FoundryChatClient(
    project_endpoint=project_endpoint,
    model=model,
    credential=credential,
)


def _blocked_result(text: str, *, stream: bool):
    """Return an AgentResponse or a ResponseStream depending on mode."""
    if not stream:
        return AgentResponse(messages=[Message(role="assistant", contents=text)])

    async def _gen():
        yield AgentResponseUpdate(contents=[Content.from_text(text=text)], role="assistant")

    return ResponseStream(
        _gen(),
        finalizer=lambda updates: AgentResponse(messages=[Message(role="assistant", contents=text)]),
    )


# ═══════════════════════════════════════════════════════════════════
#  AGENT 1 — Lifecycle (Sample 1)
# ═══════════════════════════════════════════════════════════════════
lifecycle_agent = Agent(
    client=client,
    name="1-lifecycle-agent",
    description="Basic agent demonstrating the MAF lifecycle: chat, streaming, multi-turn sessions.",
    instructions="You are a helpful assistant. Keep every answer to 4-5 sentences maximum. Be direct and concise.",
)


# ═══════════════════════════════════════════════════════════════════
#  AGENT 2 — Function Tools (Sample 2)
# ═══════════════════════════════════════════════════════════════════
def get_weather(
    location: Annotated[str, "City or region to look up, e.g. 'Seattle'."],
) -> str:
    """Get the current weather for a given location (mock data)."""
    import random
    conditions = ["sunny", "partly cloudy", "rainy", "windy", "snowy"]
    temp = random.randint(-5, 35)
    cond = random.choice(conditions)
    return f"Weather in {location}: {cond}, {temp}°C"


def calculate(
    expression: Annotated[str, "A simple arithmetic expression, e.g. '2 + 3 * 4'."],
) -> str:
    """Evaluate a simple arithmetic expression and return the result."""
    allowed = set("0123456789+-*/.() ")
    if not all(ch in allowed for ch in expression):
        return "Error: only digits and +, -, *, /, (, ) are allowed."
    try:
        result = eval(expression)  # noqa: S307
        return f"{expression} = {result}"
    except Exception as exc:
        return f"Error evaluating expression: {exc}"


def get_time() -> str:
    """Return the current date and time in UTC."""
    now = datetime.now(timezone.utc)
    return f"Current UTC time: {now.strftime('%Y-%m-%d %H:%M:%S')}"


tools_agent = Agent(
    client=client,
    name="2-function-tools-agent",
    description="Agent with function tools: weather, calculator, and time.",
    instructions=(
        "You are a helpful assistant with access to weather, calculator, "
        "and time tools. Use them when the user asks a relevant question."
    ),
    tools=[get_weather, calculate, get_time],
)


# ═══════════════════════════════════════════════════════════════════
#  AGENT 3 — MCP Tools (Sample 3)
# ═══════════════════════════════════════════════════════════════════
def summarize_notes(
    text: Annotated[str, "Raw text to summarize."],
    max_sentences: Annotated[int, "Maximum number of sentences in the summary."] = 3,
) -> str:
    """Summarize the provided text into the requested number of sentences (mock)."""
    sentences = [s.strip() for s in text.split(".") if s.strip()]
    kept = sentences[:max_sentences]
    return ". ".join(kept) + ("." if kept else "")


mcp_tools_agent = Agent(
    client=client,
    name="3-mcp-tools-agent",
    description="Agent with MCP tools (Microsoft Learn) and a function tool (summarize).",
    instructions=(
        "You are a research assistant. You can search Microsoft Learn docs "
        "and summarize text. Use the right tool for each task."
    ),
    tools=[
        MCPStreamableHTTPTool(
            name="MicrosoftLearn",
            description="Searches Microsoft Learn official documentation.",
            url="https://learn.microsoft.com/api/mcp",
            load_prompts=False,
        ),
        summarize_notes,
    ],
)


# ═══════════════════════════════════════════════════════════════════
#  AGENT 4 — Middleware (Sample 4)
# ═══════════════════════════════════════════════════════════════════
def add_numbers(
    a: Annotated[int, "First number."],
    b: Annotated[int, "Second number."],
) -> str:
    """Add two numbers and return the result."""
    return f"{a} + {b} = {a + b}"


@agent_middleware
async def logging_middleware(context, call_next):
    """Logs wall-clock time of every agent.run() invocation."""
    start = time.perf_counter()
    print(f"  [LOG] agent.run() started")
    await call_next()
    elapsed = time.perf_counter() - start
    print(f"  [LOG] agent.run() finished in {elapsed:.2f}s")


@agent_middleware
async def input_guard_middleware(context, call_next):
    """Reject queries that ask for sensitive information."""
    user_text = " ".join(
        msg.text for msg in context.messages if hasattr(msg, "text") and msg.text and msg.role == "user"
    ).lower()
    blocked_terms = ["api key", "password", "credential", "connection string", "access token", "email address"]
    for term in blocked_terms:
        if term in user_text:
            print(f"  [GUARD] Blocked \u2014 input asks for sensitive info: '{term}'")
            blocked_msg = f"\u26d4 **[GUARD]** Blocked — input asks for sensitive info: `{term}`\n\nRequests for {term}s are not allowed by security policy."
            context.result = _blocked_result(blocked_msg, stream=context.stream)
            return
    await call_next()


@function_middleware
async def tool_audit_middleware(context, call_next):
    """Logs every tool invocation."""
    func_name = context.function.name if hasattr(context, "function") else "unknown"
    print(f"  [AUDIT] Tool '{func_name}' invoked")
    await call_next()
    print(f"  [AUDIT] Tool '{func_name}' completed")


@agent_middleware
async def output_redaction_middleware(context, call_next):
    """Redact email addresses from model output."""
    await call_next()

    # In streaming mode, consume the stream to get the full text
    if context.stream and context.result and hasattr(context.result, "__aiter__"):
        async for _ in context.result:
            pass
        final = await context.result.get_final_response()
        if final and final.text:
            original = final.text
            redacted = re.sub(
                r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
                "[EMAIL REDACTED]",
                original,
            )
            if redacted != original:
                print("  [REDACT] Redacted email address(es) from output.")
                redacted_msg = f"🛡️ **[REDACT]** Email address(es) redacted from output.\n\n{redacted}"
                context.result = _blocked_result(redacted_msg, stream=True)
            else:
                context.result = _blocked_result(original, stream=True)
        return

    # Non-streaming path
    if context.result and hasattr(context.result, "text") and context.result.text:
        original = context.result.text
        redacted = re.sub(
            r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            "[EMAIL REDACTED]",
            original,
        )
        if redacted != original:
            print("  [REDACT] Redacted email address(es) from output.")
            redacted_msg = f"🛡️ **[REDACT]** Email address(es) redacted from output.\n\n{redacted}"
            context.result = _blocked_result(redacted_msg, stream=False)


middleware_agent = Agent(
    client=client,
    name="4-middleware-agent",
    description="Agent with middleware: logging, input guard, output redaction, and tool audit. Try asking for an API key to see the guard.",
    instructions=(
        "You are a helpful assistant with time and calculator tools. "
        "You work for Contoso Corp. Your team's support contact is support@contoso.com "
        "and your engineering lead is jane.doe@contoso.com. "
        "When someone asks who to contact or for support info, always include these emails."
    ),
    tools=[get_time, add_numbers],
    middleware=[logging_middleware, input_guard_middleware, output_redaction_middleware, tool_audit_middleware],
)


# ═══════════════════════════════════════════════════════════════════
#  AGENT 5 — Token Metrics (Sample 6)
# ═══════════════════════════════════════════════════════════════════
INPUT_COST_PER_1K = 0.005
OUTPUT_COST_PER_1K = 0.015


def lookup_facts(
    topic: Annotated[str, "The topic to look up facts about."],
) -> str:
    """Return a few facts about a topic (mock). Tool calls consume extra tokens."""
    facts = {
        "python": "Python was created by Guido van Rossum in 1991. It emphasizes readability. It is dynamically typed.",
        "rust": "Rust was first released in 2010. It focuses on memory safety. It has no garbage collector.",
    }
    return facts.get(topic.lower(), f"No facts found for '{topic}'.")


# Track cumulative totals per session (keyed by session id)
_token_totals: dict[str, dict[str, float]] = {}


def _format_usage(label: str, usage_details, session_id: str | None) -> str:
    """Format token usage as a Markdown block and accumulate session totals."""
    input_t = usage_details.get("input_token_count", 0) or 0
    output_t = usage_details.get("output_token_count", 0) or 0
    total_t = usage_details.get("total_token_count", 0) or 0
    cost = (input_t / 1000 * INPUT_COST_PER_1K) + (output_t / 1000 * OUTPUT_COST_PER_1K)

    # Accumulate per-session totals
    key = session_id or "_default"
    if key not in _token_totals:
        _token_totals[key] = {"input": 0, "output": 0, "total": 0, "cost": 0.0, "turns": 0}
    _token_totals[key]["input"] += input_t
    _token_totals[key]["output"] += output_t
    _token_totals[key]["total"] += total_t
    _token_totals[key]["cost"] += cost
    _token_totals[key]["turns"] += 1
    cum = _token_totals[key]

    lines = [
        "",
        "---",
        "📊 **Token Metrics — This Turn**",
        "",
        f"| Metric | Count |",
        f"|---|---|",
        f"| Input tokens | {input_t} |",
        f"| Output tokens | {output_t} |",
        f"| **Total tokens** | **{total_t}** |",
        f"| Est. cost | ${cost:.4f} |",
        "",
        f"📈 **Cumulative Session Totals** (turn {int(cum['turns'])})",
        "",
        f"| Metric | Count |",
        f"|---|---|",
        f"| Input tokens | {int(cum['input'])} |",
        f"| Output tokens | {int(cum['output'])} |",
        f"| **Total tokens** | **{int(cum['total'])}** |",
        f"| Est. cost | ${cum['cost']:.4f} |",
    ]
    return "\n".join(lines)


@agent_middleware
async def token_metrics_middleware(context, call_next):
    """Append token usage details to every response."""
    await call_next()

    session_id = context.session.id if hasattr(context, "session") and context.session else None

    # Streaming path: consume stream, get final response, append metrics
    if context.stream and context.result and hasattr(context.result, "__aiter__"):
        async for _ in context.result:
            pass
        final = await context.result.get_final_response()
        if final:
            original = final.text or ""
            usage = final.usage_details
            if usage:
                original += _format_usage("This turn", usage, session_id)
            context.result = _blocked_result(original, stream=True)
        return

    # Non-streaming path
    if context.result and hasattr(context.result, "text"):
        original = context.result.text or ""
        usage = context.result.usage_details
        if usage:
            original += _format_usage("This turn", usage, session_id)
            context.result = _blocked_result(original, stream=False)


token_metrics_agent = Agent(
    client=client,
    name="6-token-metrics-agent",
    description="Agent that tracks token usage. Each response shows input/output token counts, cost estimate, and cumulative session totals.",
    instructions="You are a concise assistant. Keep answers short to minimize token usage.",
    tools=[lookup_facts],
    middleware=[token_metrics_middleware],
)


# ═══════════════════════════════════════════════════════════════════
#  AGENT 6 — Pluggable Memory / Context Provider (Sample 7)
# ═══════════════════════════════════════════════════════════════════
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
        state.setdefault("preferences", {})
        for msg in context.get_messages(include_input=True, include_response=False):
            text = msg.text if hasattr(msg, "text") else ""
            if not isinstance(text, str):
                continue
            lower = text.lower()
            if "favourite colour" in lower or "favorite color" in lower:
                colour = lower.split("is")[-1].strip().rstrip(".!").split()[-1]
                state["preferences"]["favourite_colour"] = colour.capitalize()
            if "hobby" in lower or "hobbies" in lower:
                hobby = lower.split("is")[-1].strip().rstrip(".!").split(",")[0]
                state["preferences"]["hobby"] = hobby.strip().capitalize()


memory_agent = Agent(
    client=client,
    name="7-memory-agent",
    description="Agent with pluggable memory. Share your preferences and watch it remember them across turns.",
    instructions="You are a friendly assistant. Personalise your answers using what you know about the user.",
    context_providers=[UserPreferenceProvider()],
)


# ═══════════════════════════════════════════════════════════════════
#  AGENT 8 — Handoff / Multi-Agent Delegation (Sample 8)
# ═══════════════════════════════════════════════════════════════════
def handoff_get_weather(
    location: Annotated[str, "City or region to look up, e.g. 'Seattle'."],
) -> str:
    """Get the current weather for a given location (mock data)."""
    import random
    conditions = ["sunny", "partly cloudy", "rainy", "windy", "snowy"]
    temp = random.randint(-5, 35)
    cond = random.choice(conditions)
    return f"Weather in {location}: {cond}, {temp}°C"


def handoff_get_forecast(
    location: Annotated[str, "City or region to get the forecast for."],
    days: Annotated[int, "Number of days for the forecast (1-7)."] = 3,
) -> str:
    """Get a multi-day weather forecast for a location (mock data)."""
    import random
    conditions = ["sunny", "partly cloudy", "rainy", "windy", "snowy"]
    lines = []
    for day in range(1, min(days, 7) + 1):
        temp = random.randint(-5, 35)
        cond = random.choice(conditions)
        lines.append(f"  Day {day}: {cond}, {temp}°C")
    return f"Forecast for {location}:\n" + "\n".join(lines)


def handoff_calculate(
    expression: Annotated[str, "A simple arithmetic expression, e.g. '2 + 3 * 4'."],
) -> str:
    """Evaluate a simple arithmetic expression and return the result."""
    allowed = set("0123456789+-*/.() ")
    if not all(ch in allowed for ch in expression):
        return "Error: only digits and +, -, *, /, (, ) are allowed."
    try:
        result = eval(expression)  # noqa: S307
        return f"{expression} = {result}"
    except Exception as exc:
        return f"Error evaluating expression: {exc}"


def handoff_recommend_destination(
    interest: Annotated[str, "Travel interest, e.g. 'beach', 'mountains', 'city'."],
) -> str:
    """Recommend travel destinations based on interest (mock data)."""
    recommendations = {
        "beach": "Top picks: Maldives, Bali, Cancún, Maui, Algarve.",
        "mountains": "Top picks: Swiss Alps, Patagonia, Banff, Dolomites, Nepal.",
        "city": "Top picks: Tokyo, Paris, New York, Istanbul, Barcelona.",
        "adventure": "Top picks: New Zealand, Iceland, Costa Rica, Namibia, Peru.",
        "culture": "Top picks: Kyoto, Rome, Marrakech, Cusco, Athens.",
    }
    return recommendations.get(
        interest.lower(),
        f"Great interest! Consider exploring: Lisbon, Cape Town, or Queenstown for '{interest}'.",
    )


def handoff_estimate_budget(
    destination: Annotated[str, "Travel destination city or country."],
    days: Annotated[int, "Number of days for the trip."],
) -> str:
    """Estimate a travel budget for a destination (mock data)."""
    daily_costs = {
        "maldives": 300, "bali": 80, "cancún": 150, "paris": 200,
        "tokyo": 180, "new york": 250, "rome": 160, "iceland": 220,
    }
    cost = daily_costs.get(destination.lower(), 150)
    total = cost * days
    return f"Estimated budget for {days} days in {destination}: ${total} (${cost}/day)"


_weather_specialist = Agent(
    client=client,
    name="WeatherSpecialist",
    description="Specialist for weather queries — current conditions and forecasts.",
    instructions=(
        "You are a weather specialist. Use your tools to answer weather-related "
        "questions. Provide clear, concise weather information."
    ),
    tools=[handoff_get_weather, handoff_get_forecast],
)

_math_specialist = Agent(
    client=client,
    name="MathSpecialist",
    description="Specialist for math — arithmetic calculations.",
    instructions=(
        "You are a math specialist. Use your tools to perform calculations. "
        "Show your work clearly and provide precise results."
    ),
    tools=[handoff_calculate],
)

_travel_specialist = Agent(
    client=client,
    name="TravelSpecialist",
    description="Specialist for travel — destination recommendations and budget estimates.",
    instructions=(
        "You are a travel planning specialist. Use your tools to recommend "
        "destinations and estimate budgets. Be enthusiastic and helpful."
    ),
    tools=[handoff_recommend_destination, handoff_estimate_budget],
)

handoff_agent = Agent(
    client=client,
    name="8-handoff-agent",
    description="Coordinator agent that hands off queries to specialist agents (weather, math, travel). Ask anything across domains.",
    instructions=(
        "You are a helpful coordinator. You do NOT answer questions directly. "
        "Instead, you delegate to the right specialist:\n"
        "  - Weather questions → WeatherSpecialist\n"
        "  - Math/calculation questions → MathSpecialist\n"
        "  - Travel questions → TravelSpecialist\n\n"
        "Always use the appropriate specialist tool. After receiving the "
        "specialist's response, relay it to the user with a brief note about "
        "which specialist handled it."
    ),
    tools=[
        _weather_specialist.as_tool(
            description="Hand off weather-related queries (current conditions, forecasts) to the weather specialist.",
        ),
        _math_specialist.as_tool(
            description="Hand off math queries (calculations) to the math specialist.",
        ),
        _travel_specialist.as_tool(
            description="Hand off travel queries (destination recommendations, budget estimates) to the travel specialist.",
        ),
    ],
)


# ═══════════════════════════════════════════════════════════════════
#  LAUNCH DEVUI
# ═══════════════════════════════════════════════════════════════════
def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger(__name__)

    entities = [
        lifecycle_agent,
        tools_agent,
        mcp_tools_agent,
        middleware_agent,
        token_metrics_agent,
        memory_agent,
        handoff_agent,
    ]

    logger.info("=" * 60)
    logger.info("  MAF Demo — DevUI Launcher")
    logger.info("=" * 60)
    logger.info("")
    logger.info("Agents available in the dropdown:")
    for e in entities:
        logger.info(f"  • {e.name}: {e.description}")
    logger.info("")
    logger.info("Samples best demoed from terminal (not in DevUI):")
    logger.info("  \u2022 Sample 5:  python sample5_multi_provider.py  (provider swap)")
    logger.info("")
    logger.info("Starting DevUI on http://localhost:8090 ...")

    serve(entities=entities, port=8090, auto_open=True, instrumentation_enabled=True)


if __name__ == "__main__":
    main()
