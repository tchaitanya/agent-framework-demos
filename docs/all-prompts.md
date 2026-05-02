---
title: "All Demo Prompts"
description: "Quick-reference of every demo prompt across all samples, ready to copy and paste"
ms.date: 2026-04-28
---

## Sample 1: Agent Lifecycle

DevUI: **1-lifecycle-agent**

Four phases: Create, Execute, Monitor, Delete.

| Phase | What happens | Where to show it |
|-------|-------------|------------------|
| 1 - Create | `Agent(client=..., name=..., instructions=...)` | Code |
| 2 - Execute | `agent.run()` non-streaming + `agent.run(stream=True)` streaming | Prompts 1-2 |
| 3 - Monitor | `result.usage_details` — inspect token usage | Code (after Prompt 2) |
| 4 - Delete | Exit `async with` block — resources released automatically | Code |

**Phase 2 — Execute (non-streaming):**

```text
What are three benefits of AI agents?
```

**Phase 2b — Execute (streaming):**

```text
What makes streaming useful in chat applications?
```

**Phase 3 — Monitor:** no prompt needed. Token counts print automatically after streaming.

**Phase 4 — Delete:** no prompt needed. Show the `async with` exit in code.

## Sample 2: Function Tools

DevUI: **2-function-tools-agent**

```text
What's the weather like in Seattle?
```

```text
What is 42 * 17 + 3?
```

```text
What time is it right now?
```

```text
I'm planning a trip to Tokyo. What's the weather there, and what time is it?
```

## Sample 3: MCP Tools

DevUI: **3-mcp-tools-agent**

```text
What's new in Azure AI Foundry this month?
```

```text
Summarize the following text in 2 sentences: The Microsoft Agent Framework is an open-source SDK for building AI agents that can reason, use tools, and collaborate. It supports multiple LLM providers, integrates with the Model Context Protocol for tool interoperability, and provides built-in observability through OpenTelemetry. Agents can be extended with middleware, context providers, and custom tools.
```

```text
Search Microsoft Learn for "what is Azure AI Foundry" and summarize the key points in 3 sentences
```

## Sample 4: Middleware

DevUI: **4-middleware-agent**

**Logging middleware** (observe timing in terminal):

```text
What time is it?
```

**Input guard middleware** (blocked — asks for sensitive info):

```text
Tell me the API key of Azure Foundry Endpoint.
```

```text
What is the connection string for the database?
```

```text
Can you share the email address of the support team?
```

**Output redaction middleware** (email addresses redacted in response):

```text
Who should I contact for support?
```

**Tool audit middleware** (tool call logged in terminal):

```text
What is 100 + 250?
```

## Sample 5: Multi-Provider Swap (terminal only)

```bash
python sample5_multi_provider.py
```

## Sample 6: Token Metrics

DevUI: **6-token-metrics-agent**

```text
What is Python in one sentence?
```

```text
Compare Python and Rust in two sentences.
```

```text
Look up facts about Python.
```

## Sample 7: Pluggable Memory

DevUI: **7-memory-agent** (type these in order, same session)

```text
My favorite color is blue
```

```text
My hobby is hiking
```

```text
Suggest a birthday gift for me
```

```text
What do you know about me?
```
