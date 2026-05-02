---
title: "Sample 5: Pluggable Memory (Context Provider)"
description: "Demo guide for the ContextProvider pattern that gives agents persistent memory across turns"
ms.date: 2026-04-27
ms.topic: tutorial
---

## Pillar

Extensibility

## What this sample teaches

`ContextProvider` is MAF's extension point for pluggable memory. It hooks into the agent
lifecycle with `before_run()` (inject context) and `after_run()` (extract and persist data).
State survives across conversation turns within a session.

## DevUI agent

Select **7-memory-agent** from the dropdown.

## Demo prompts

Type these prompts in order within the same session. The sequence matters because each
turn builds on the previous state.

### Prompt 1: Share a preference

```text
My favorite color is blue
```

### Prompt 2: Share another preference

```text
My hobby is hiking
```

### Prompt 3: Test recall

```text
Suggest a birthday gift for me
```

### Prompt 4: Verify persistence

```text
What do you know about me?
```

## Talking points

- `ContextProvider` separates memory logic from agent logic. The agent code stays clean.
- `before_run()` injects dynamic instructions based on persisted state.
- `after_run()` extracts structured data from the conversation.
- State lives in `session.state`, a dictionary that survives across turns.
- In production, back the state with a database, Redis, or Cosmos DB.

## Code highlight

Open [sample5_context_provider.py](../sample5_context_provider.py) and point to:

```python
class UserPreferenceProvider(ContextProvider):
    async def before_run(self, *, context, state, **kw):
        prefs = state.get("preferences", {})
        if prefs:
            context.extend_instructions(self.source_id, f"Known preferences: {prefs}")

    async def after_run(self, *, context, state, **kw):
        # Extract preferences from user messages and store in state
        state["preferences"]["favourite_colour"] = "Blue"

Agent(client=client, context_providers=[UserPreferenceProvider()])
```
