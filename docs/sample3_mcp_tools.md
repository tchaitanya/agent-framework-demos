---
title: "Sample 3: MCP Tools"
description: "Demo guide for connecting agents to external MCP servers alongside function tools"
ms.date: 2026-04-27
ms.topic: tutorial
---

## Pillar

Open Standards

## What this sample teaches

Agents connect to external tool servers using the Model Context Protocol (MCP). MCP tools
and function tools can be mixed in the same `tools=` list, giving the agent access to both
local functions and remote services.

## DevUI agent

Select **3-mcp-tools-agent** from the dropdown.

## Demo prompts

### Prompt 1: Search Microsoft Learn docs

```text
What's new in Azure AI Foundry this month?
```

### Prompt 2: Use the function tool

```text
Summarize the following text in 2 sentences: The Microsoft Agent Framework is an open-source SDK for building AI agents that can reason, use tools, and collaborate. It supports multiple LLM providers, integrates with the Model Context Protocol for tool interoperability, and provides built-in observability through OpenTelemetry. Agents can be extended with middleware, context providers, and custom tools.
```

### Prompt 3: Combine both in one turn

```text
Search Microsoft Learn for "what is Azure AI Foundry" and summarize the key points in 3 sentences
```

## Talking points

- `MCPStreamableHTTPTool` connects to any MCP server over HTTP (Streamable HTTP transport).
- The standalone script also uses `MCPStdioTool` for Playwright (stdio transport), but
  that is excluded from DevUI to avoid npx dependencies during the demo.
- MCP is an open standard. Any MCP-compatible server works with MAF.
- The `tools=` list treats MCP tools and function tools identically.

## Code highlight

Open [sample3_mcp_tools.py](../sample3_mcp_tools.py) and point to:

```python
Agent(
    client=client,
    tools=[
        MCPStreamableHTTPTool(
            name="MicrosoftLearn",
            url="https://learn.microsoft.com/api/mcp",
        ),
        summarize_notes,  # regular function tool alongside MCP
    ],
)
```
