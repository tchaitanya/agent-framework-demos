---
title: Presenter Notes
description: "What to point out during each demo prompt across all samples"
ms.date: 2026-04-27
ms.topic: reference
---

## Sample 1: Agent Lifecycle (1-lifecycle-agent)

The prompts here are simple chat messages. You explain the lifecycle by walking through
the code in `sample1_agent_lifecycle.py`, not by asking the agent about it.

### Before typing anything

Show the DevUI startup log that says "Registered in-memory entity". Explain that
Phase 1 (create `FoundryChatClient`) and Phase 2 (instantiate `Agent` via async context
manager) already happened when the server started.

### Prompt 1: Single-turn chat

The agent receives your message and returns a response. Point to the code for Phase 3
(`await agent.run("...")`) — this is the non-streaming path. DevUI streams by default,
so you can also mention Phase 4 (streaming) as the tokens arrive incrementally.

### Prompt 2: Follow-up in the same session

The agent remembers the previous question and gives a contextual answer. Point to the
code for Phase 5 (`agent.create_session()`) and explain that DevUI creates a session
automatically, holding conversation history in memory across turns.

### Prompt 3: Test conversation memory

The agent recalls both previous turns, proving session state persists. Mention Phase 6
(cleanup): in the standalone script, exiting the `async with` block releases resources
automatically. In DevUI the agents stay alive for the server's lifetime.

## Sample 2: Function Tools (2-function-tools-agent)

### Prompt 1: Weather tool

The agent calls `get_weather("Seattle")` automatically. Check the **Tools** tab in DevUI
to see the tool invocation and returned mock data.

### Prompt 2: Calculator tool

The agent calls `calculate("42 * 17 + 3")` and returns the exact result. The model
delegates math to the tool rather than guessing.

### Prompt 3: Time tool

The agent calls `get_time()` with no arguments. The tool has no parameters, demonstrating
that the schema generation handles zero-arg functions.

### Prompt 4: Multi-tool reasoning

The agent calls both `get_weather` and `get_time` in the same turn. The model decides
which tools to call and in what order. Check the Tools tab for both calls.

## Sample 3: MCP Tools (3-mcp-tools-agent)

### Prompt 1: Search Microsoft Learn docs

The agent calls the `MicrosoftLearn` MCP tool, which connects to
`https://learn.microsoft.com/api/mcp` via HTTP transport. Check the Tools tab to see the
MCP request and response. This is a real, live call to Microsoft's MCP server.

### Prompt 2: Function tool

The agent calls the local `summarize_notes` function tool, not the MCP server. The model
picks the right tool based on the task.

### Prompt 3: Combine both in one turn

The agent may chain the MCP tool (search) with the function tool (summarize) in a single
turn. This demonstrates mixing MCP and function tools seamlessly.

## Sample 4: Middleware (4-middleware-agent)

### Prompt 1: Normal request (observe middleware logging)

Check the terminal running `devui_demo.py`. You will see:

```text
[LOG] agent.run() started
[AUDIT] Tool 'get_time' invoked
[AUDIT] Tool 'get_time' completed
[LOG] agent.run() finished in X.XXs
```

Three middleware layers fired: `logging_middleware` timed the call,
`input_guard_middleware` allowed it through, and `tool_audit_middleware` logged the
tool invocation.

### Prompt 2: Trigger the input guard

The response is empty or the agent does not reply. Check the terminal:

```text
[GUARD] Blocked — input contains banned word 'secret'.
```

The `input_guard_middleware` detected the word "secret" and stopped the pipeline before
the request reached the model. No tokens were consumed.

### Prompt 3: Tool audit with calculator

The terminal shows the audit trail for `add_numbers`:

```text
[AUDIT] Tool 'add_numbers' invoked
[AUDIT] Tool 'add_numbers' completed
```

### Prompt 4: Another blocked attempt

Blocked again. The guard uses a simple substring match. In production, you would connect
to Azure AI Content Safety or a custom classifier.

## Sample 5: Multi-Provider Swap (terminal only)

Run `python sample5_multi_provider.py` from the terminal. This sample swaps client
constructors to show the same agent on Foundry, OpenAI, and Ollama.

## Sample 6: Token Metrics (6-token-metrics-agent)

### Prompt 1: Simple question

Ask a short question. After the response, check `result.usage_details` in the code to see
input, output, and total token counts.

### Prompt 2: Comparison question

A longer response consumes more output tokens. Compare the counts to the previous turn.

### Prompt 3: Tool call

The `lookup_facts` tool call adds extra tokens. Compare the usage to a pure inference turn.

## Sample 7: Pluggable Memory (7-memory-agent)
