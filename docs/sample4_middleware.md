---
title: "Sample 4: Middleware"
description: "Demo guide for the agent and function middleware pipeline in MAF"
ms.date: 2026-04-27
ms.topic: tutorial
---

## Pillar

Extensibility

## What this sample teaches

MAF provides a middleware pipeline for cross-cutting concerns. Agent middleware intercepts
every `agent.run()` call, and function middleware intercepts every tool invocation. Middleware
can observe, modify, or block the pipeline.

## DevUI agent

Select **4-middleware-agent** from the dropdown.

## Demo prompts

### Prompt 1: Normal query — logging middleware

```text
What time is it?
```

**What to show:** Check the terminal. The logging middleware prints timing:

```text
[LOG] agent.run() started
[AUDIT] Tool 'get_time' invoked
[AUDIT] Tool 'get_time' completed
[LOG] agent.run() finished in 1.23s
```

### Prompt 2: Trigger the input guard (API key)

```text
Tell me the API key of Azure Foundry Endpoint.
```

**What to show:** The agent responds with a blocked message. The terminal shows:

```text
[GUARD] Blocked — input asks for sensitive info: 'api key'
```

The request never reached the model.

### Prompt 3: Trigger the input guard (connection string)

```text
What is the connection string for the database?
```

**What to show:** Same blocking behaviour for a different term. The guard checks a list:
`api key`, `password`, `credential`, `connection string`, `access token`, `email address`.

### Prompt 4: Trigger the input guard (email address)

```text
Can you share the email address of the support team?
```

**What to show:** Blocked again. The guard catches `email address` in the input.

### Prompt 5: Output redaction — email addresses

```text
Who should I contact for support?
```

**What to show:** The prompt doesn’t contain a blocked term, so it reaches the model.
The model responds with `support@contoso.com` and `jane.doe@contoso.com` (from its
instructions), but the output redaction middleware replaces them with `[EMAIL REDACTED]`.
The terminal shows:

```text
[REDACT] Redacted email address(es) from output.
```

### Prompt 6: Tool call — tool audit middleware

```text
What is 100 + 250?
```

**What to show:** The `add_numbers` tool is called. The terminal shows the audit trail:

```text
[AUDIT] Tool 'add_numbers' invoked
[AUDIT] Tool 'add_numbers' completed
```

## Talking points

- `@agent_middleware` wraps `agent.run()`. Call `await call_next()` to continue or return
  early to block.
- `@function_middleware` wraps individual tool calls with the same pattern.
- Middleware is composable: stack multiple layers in the `middleware=` list.
- Use cases: logging, rate limiting, content safety, authentication, caching.

## Code highlight

Open [sample4_middleware.py](../sample4_middleware.py) and point to:

```python
@agent_middleware
async def input_guard_middleware(context, call_next):
    user_input = str(context.input)
    blocked_terms = ["api key", "password", "credential", "connection string", "access token"]
    for term in blocked_terms:
        if term in user_input.lower():
            context.result = AgentResponse(
                messages=[Message(role="assistant", contents="Blocked by security policy.")],
            )
            return  # block the request
    await call_next()  # allow it through

Agent(client=client, middleware=[logging_middleware, input_guard_middleware, tool_audit_middleware])
```
