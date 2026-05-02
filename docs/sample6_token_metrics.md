---
title: "Sample 9: Token Metrics"
description: "Demo guide for tracking token usage and estimating cost per agent turn"
ms.date: 2026-04-27
ms.topic: tutorial
---

## Pillar

Enterprise Readiness

## What this sample teaches

Every `AgentResponse` includes `usage_details` with input, output, and total token counts.
You can use these to track consumption, estimate cost, and set budgets per conversation.

## DevUI agent

Select **8-token-metrics-agent** from the dropdown.

## Demo prompts

### Prompt 1: Short answer (low token cost)

```text
What is Python in one sentence?
```

### Prompt 2: Longer answer (higher token cost)

```text
Compare Python and Rust in two sentences.
```

### Prompt 3: Trigger a tool call (observe token overhead)

```text
Look up facts about Python.
```

## Talking points

- `result.usage_details` exposes `input_token_count`, `output_token_count`, and `total_token_count`.
- For streaming, call `await stream.get_final_response()` — the returned `AgentResponse` has the same usage details.
- Tool calls add token overhead: the tool schema, arguments, and result all count toward the total.
- In production, accumulate totals across turns to enforce per-session or per-user token budgets.
- Pair with OpenTelemetry (DevUI `instrumentation_enabled=True`) to log token usage to your observability backend.

## Code highlight

Open [sample6_token_metrics.py](../sample6_token_metrics.py) and point to:

```python
result = await agent.run(query)
print(f"Tokens used: {result.usage_details['total_token_count']}")
print(f"  Input:  {result.usage_details['input_token_count']}")
print(f"  Output: {result.usage_details['output_token_count']}")
```

For streaming runs, metrics come from the final response:

```python
stream = agent.run(query, stream=True)
async for chunk in stream:
    print(chunk.text, end="")
final = await stream.get_final_response()
print(f"Tokens: {final.usage_details['total_token_count']}")
```
