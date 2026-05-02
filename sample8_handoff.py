"""
Sample 8 - Agent Handoff

Demonstrates how a coordinator agent can hand off tasks to specialist agents
using the Agent.as_tool() pattern:

  1. Define specialist agents — each with focused instructions and tools.
  2. Convert specialists to tools via agent.as_tool().
  3. Give those tools to a coordinator agent that decides which specialist
     to delegate to based on the user's query.

This sample creates three specialists:
  - WeatherAgent   – handles weather lookups
  - MathAgent      – handles arithmetic calculations
  - TravelAgent    – handles travel recommendations

The coordinator agent routes incoming queries to the appropriate specialist.

Usage:
  1. Copy .env.template to .env and fill in your values.
  2. Run:  python sample8_handoff.py
"""

import asyncio
import os
from typing import Annotated

from dotenv import load_dotenv

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential


# ── Specialist tools ───────────────────────────────────────────────
# Each specialist agent gets its own tools relevant to its domain.

def get_weather(
    location: Annotated[str, "City or region to look up, e.g. 'Seattle'."],
) -> str:
    """Get the current weather for a given location (mock data)."""
    import random
    conditions = ["sunny", "partly cloudy", "rainy", "windy", "snowy"]
    temp = random.randint(-5, 35)
    cond = random.choice(conditions)
    return f"Weather in {location}: {cond}, {temp}°C"


def get_forecast(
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


def calculate(
    expression: Annotated[str, "A simple arithmetic expression, e.g. '2 + 3 * 4'."],
) -> str:
    """Evaluate a simple arithmetic expression and return the result."""
    allowed = set("0123456789+-*/.() ")
    if not all(ch in allowed for ch in expression):
        return "Error: only digits and +, -, *, /, (, ) are allowed."
    try:
        result = eval(expression)  # safe: input is restricted to digits/operators  # noqa: S307
        return f"{expression} = {result}"
    except Exception as exc:
        return f"Error evaluating expression: {exc}"


def unit_convert(
    value: Annotated[float, "The numeric value to convert."],
    from_unit: Annotated[str, "Source unit, e.g. 'km', 'miles', 'kg', 'lbs'."],
    to_unit: Annotated[str, "Target unit, e.g. 'km', 'miles', 'kg', 'lbs'."],
) -> str:
    """Convert between common units (mock — supports km/miles, kg/lbs, C/F)."""
    conversions = {
        ("km", "miles"): 0.621371,
        ("miles", "km"): 1.60934,
        ("kg", "lbs"): 2.20462,
        ("lbs", "kg"): 0.453592,
        ("c", "f"): lambda v: v * 9 / 5 + 32,
        ("f", "c"): lambda v: (v - 32) * 5 / 9,
    }
    key = (from_unit.lower(), to_unit.lower())
    factor = conversions.get(key)
    if factor is None:
        return f"Unsupported conversion: {from_unit} → {to_unit}"
    if callable(factor):
        result = factor(value)
    else:
        result = value * factor
    return f"{value} {from_unit} = {result:.2f} {to_unit}"


def recommend_destination(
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


def estimate_budget(
    destination: Annotated[str, "Travel destination city or country."],
    days: Annotated[int, "Number of days for the trip."],
) -> str:
    """Estimate a travel budget for a destination (mock data)."""
    # Very rough per-day cost estimates
    daily_costs = {
        "maldives": 300, "bali": 80, "cancún": 150, "paris": 200,
        "tokyo": 180, "new york": 250, "rome": 160, "iceland": 220,
    }
    cost = daily_costs.get(destination.lower(), 150)
    total = cost * days
    return f"Estimated budget for {days} days in {destination}: ${total} (${cost}/day)"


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

    credential = DefaultAzureCredential()
    client = FoundryChatClient(
        project_endpoint=project_endpoint,
        model=model,
        credential=credential,
    )

    # ── Step 1: Create specialist agents ───────────────────────────
    section("Step 1 – Create specialist agents")

    weather_agent = Agent(
        client=client,
        name="WeatherAgent",
        description="Specialist for weather queries — current conditions and forecasts.",
        instructions=(
            "You are a weather specialist. Use your tools to answer weather-related "
            "questions. Provide clear, concise weather information. Always include "
            "the location and conditions in your response."
        ),
        tools=[get_weather, get_forecast],
    )

    math_agent = Agent(
        client=client,
        name="MathAgent",
        description="Specialist for math — arithmetic calculations and unit conversions.",
        instructions=(
            "You are a math specialist. Use your tools to perform calculations "
            "and unit conversions. Show your work clearly and provide precise results."
        ),
        tools=[calculate, unit_convert],
    )

    travel_agent = Agent(
        client=client,
        name="TravelAgent",
        description="Specialist for travel — destination recommendations and budget estimates.",
        instructions=(
            "You are a travel planning specialist. Use your tools to recommend "
            "destinations and estimate budgets. Be enthusiastic and helpful."
        ),
        tools=[recommend_destination, estimate_budget],
    )

    print("Created: WeatherAgent, MathAgent, TravelAgent")

    # ── Step 2: Convert specialists to tools via as_tool() ─────────
    section("Step 2 – Convert specialists to handoff tools")

    weather_tool = weather_agent.as_tool(
        description="Hand off weather-related queries (current conditions, forecasts) to the weather specialist.",
    )
    math_tool = math_agent.as_tool(
        description="Hand off math queries (calculations, unit conversions) to the math specialist.",
    )
    travel_tool = travel_agent.as_tool(
        description="Hand off travel queries (destination recommendations, budget estimates) to the travel specialist.",
    )

    print("Converted each specialist agent into a tool for the coordinator.")

    # ── Step 3: Create coordinator with handoff tools ──────────────
    section("Step 3 – Create coordinator agent with handoff tools")

    async with Agent(
        client=client,
        name="CoordinatorAgent",
        instructions=(
            "You are a helpful coordinator. You do NOT answer questions directly. "
            "Instead, you delegate to the right specialist:\n"
            "  - Weather questions → WeatherAgent\n"
            "  - Math/calculation questions → MathAgent\n"
            "  - Travel questions → TravelAgent\n\n"
            "Always use the appropriate specialist tool. After receiving the "
            "specialist's response, relay it to the user with a brief note about "
            "which specialist handled it."
        ),
        tools=[weather_tool, math_tool, travel_tool],
    ) as coordinator:
        print(f"Coordinator '{coordinator.name}' ready with handoff tools.\n")

        # ── Demo 1: Weather handoff ───────────────────────────────
        section("Demo 1 – Weather query → WeatherAgent")
        query = "What's the weather like in Tokyo?"
        print(f"User: {query}")
        result = await coordinator.run(query)
        print(f"Coordinator: {result.text}")

        # ── Demo 2: Math handoff ──────────────────────────────────
        section("Demo 2 – Math query → MathAgent")
        query = "How much is 156 * 23 + 42?"
        print(f"User: {query}")
        result = await coordinator.run(query)
        print(f"Coordinator: {result.text}")

        # ── Demo 3: Travel handoff ────────────────────────────────
        section("Demo 3 – Travel query → TravelAgent")
        query = "I want a beach vacation for 5 days. Any recommendations and budget?"
        print(f"User: {query}")
        result = await coordinator.run(query)
        print(f"Coordinator: {result.text}")

        # ── Demo 4: Multi-domain query ────────────────────────────
        section("Demo 4 – Multi-domain query (coordinator routes to multiple specialists)")
        query = "I'm planning a trip to Paris. What's the weather there and how much would 7 days cost?"
        print(f"User: {query}")
        result = await coordinator.run(query)
        print(f"Coordinator: {result.text}")

    section("Summary")
    print("The coordinator agent delegated each query to the right specialist")
    print("using Agent.as_tool() — no hardcoded routing logic needed.")
    print("The LLM decides which specialist to invoke based on the query.")


if __name__ == "__main__":
    asyncio.run(main())
