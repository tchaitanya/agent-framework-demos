---
title: "Sample 8: Agent Handoff"
description: "Demo guide for delegating tasks between agents using Agent.as_tool()"
ms.date: 2026-04-29
ms.topic: tutorial
---

## Pillar

Multi-Agent Orchestration

## What this sample teaches

A coordinator agent delegates tasks to specialist agents using `Agent.as_tool()`.
Each specialist is a fully configured agent with its own tools and instructions.
The coordinator receives them as callable tools and the LLM decides which
specialist to invoke based on the user's query — no hardcoded routing needed.

## DevUI agent

Select **8-handoff-agent** from the dropdown.

## Demo prompts

### Prompt 1: Weather handoff

```text
What's the weather like in Tokyo?
```

### Prompt 2: Math handoff

```text
How much is 156 * 23 + 42?
```

### Prompt 3: Travel handoff

```text
I want a beach vacation for 5 days. Any recommendations and budget?
```

### Prompt 4: Multi-domain query (multiple handoffs)

```text
I'm planning a trip to Paris. What's the weather there and how much would 7 days cost?
```

## Talking points

- `Agent.as_tool()` converts any agent into a `FunctionTool` another agent can call.
- The coordinator's instructions tell it *when* to delegate, but the LLM picks the tool.
- Each specialist keeps its own instructions, tools, and session — full isolation.
- A multi-domain query can trigger multiple specialist handoffs in a single turn.
- No custom routing code — the framework and model handle orchestration together.

## Code highlight

Open [sample8_handoff.py](../sample8_handoff.py) and point to:

```python
# Convert a specialist agent into a handoff tool
weather_tool = weather_agent.as_tool(
    description="Hand off weather-related queries to the weather specialist.",
)

# Give handoff tools to the coordinator
coordinator = Agent(
    client=client,
    name="CoordinatorAgent",
    tools=[weather_tool, math_tool, travel_tool],
)
```
