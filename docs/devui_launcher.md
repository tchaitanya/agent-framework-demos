---
title: "DevUI Launcher"
description: "Demo guide for the DevUI web chat interface that hosts all sample agents"
ms.date: 2026-04-27
ms.topic: tutorial
---

## What is DevUI

DevUI is the `agent-framework-devui` package that serves your agents behind a web chat
interface on `localhost`. It provides an agent dropdown, a chat window, and three
inspection tabs: **Events**, **Traces**, and **Tools**.

## How to launch

```bash
python devui_demo.py
```

This opens `http://localhost:8090` with 6 agents in the dropdown.

## Demo flow

Follow this order for a smooth demo progression:

| Order | Agent                              | Pillar               | Time  |
|-------|------------------------------------|-----------------------|-------|
| 1     | 1-lifecycle-agent                  | Foundation            | 3 min |
| 2     | 2-function-tools-agent             | Foundation            | 3 min |
| 3     | 3-mcp-tools-agent                  | Open Standards        | 3 min |
| 4     | 4-middleware-agent                 | Extensibility         | 3 min |
| 5     | 6-token-metrics-agent              | Enterprise Readiness  | 3 min |
| 6     | 7-memory-agent                     | Extensibility         | 3 min |
| 7     | (terminal) sample5_multi_provider.py | Extensibility       | 3 min |

Total estimated time: ~20 minutes.

## DevUI tabs

### Events tab

Shows real-time server-sent events for the active conversation. Each message exchange
generates events you can inspect.

### Traces tab

Displays OpenTelemetry spans for each request. Since `instrumentation_enabled=True` is set
on the DevUI server, all agents generate traces automatically. Use this tab with any agent
to show trace timelines, tool-call durations, and model inference latency.

### Tools tab

Lists tools registered on the selected agent and shows invocation details (arguments,
return values) when tools are called during a conversation.

## Tips for the demo

* Start a new conversation for each agent to keep the chat clean.
* Keep the terminal visible alongside the browser to show middleware logs (sample 4).
* Use the Traces tab during any agent conversation to visually show what OpenTelemetry captures.
* End with the terminal-only sample 5 to contrast provider swapping.
