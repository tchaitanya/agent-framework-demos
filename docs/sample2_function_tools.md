---
title: "Sample 2: Function Tools"
description: "Demo guide for attaching Python functions as tools to an MAF agent"
ms.date: 2026-04-27
ms.topic: tutorial
---

## Pillar

Agent Lifecycle (foundation)

## What this sample teaches

A plain Python function becomes an LLM-callable tool. You define it with `Annotated`
type hints and a docstring, pass it to `Agent(tools=[...])`, and the framework
auto-generates the JSON schema the model needs.

## DevUI agent

Select **2-function-tools-agent** from the dropdown.

## Demo prompts

### Prompt 1: Trigger the weather tool

```text
What's the weather like in Seattle?
```

### Prompt 2: Trigger the calculator tool

```text
What is 42 * 17 + 3?
```

### Prompt 3: Trigger the time tool

```text
What time is it right now?
```

### Prompt 4: Multi-tool reasoning

```text
I'm planning a trip to Tokyo. What's the weather there, and what time is it?
```

## Talking points

- Tools are plain functions. No decorators, no base class, no registration boilerplate.
- `Annotated[str, "description"]` becomes the parameter description in the JSON schema.
- The function docstring becomes the tool description the model sees.
- The `tools=` list accepts any mix of functions and MCP tools (shown in Sample 3).

## Code highlight

Open [sample2_function_tools.py](../sample2_function_tools.py) and point to:

```python
def get_weather(
    location: Annotated[str, "City or region to look up, e.g. 'Seattle'."],
) -> str:
    """Get the current weather for a given location (mock data)."""
    ...

Agent(client=client, tools=[get_weather, calculate, get_time])
```
