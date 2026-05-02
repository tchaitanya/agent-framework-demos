---
title: "Microsoft Agent Framework - Demo Samples"
description: "Progressive demo samples teaching MAF agent lifecycle and tool attachment patterns"
ms.date: 2026-04-27
---

## What is the Microsoft Agent Framework

The [Microsoft Agent Framework (MAF)](https://github.com/microsoft/agent-framework) is an
open-source SDK for building AI agents in Python. It provides a unified programming model to
create agents that reason, call tools, maintain conversation history, and stream responses,
all through a consistent set of APIs regardless of the underlying model provider.

### Why MAF

- **One API, many providers**: swap between Azure Foundry, OpenAI, Anthropic, Bedrock, or Ollama
  by changing one line (the client).
- **Built-in tool support**: attach Python functions or external MCP servers with the same
  `tools=` parameter.
- **Session management**: multi-turn conversations with memory that persists across turns.
- **Production-ready**: async context managers handle resource lifecycle, and streaming
  delivers tokens as they are generated.

## MAF pillars covered in this demo

| Pillar | Sample(s) | What you will see |
|--------|-----------|-------------------|
| **Agent Lifecycle** (foundation) | 1, 2 | Agent creation, streaming, sessions, function tools |
| **Open Standards** | 3 | MCP interoperability (HTTP + stdio transports) |
| **Extensibility** | 4, 5, 7 | Middleware pipeline (input guard, output redaction, tool audit), multi-provider swap, pluggable memory via ContextProvider |
| **Enterprise Readiness** | 4, 6 | Content safety middleware, identity (DefaultAzureCredential), RBAC, OpenTelemetry instrumentation, token metrics |

> Multi Agent Orchestration Patterns (workflows, group chat, handoff) are covered separately.

## What you will see in this demo

Eight progressive samples that build on each other.

| Sample | File | Concepts |
|--------|------|----------|
| 1 | `sample1_agent_lifecycle.py` | Client creation, agent instantiation, non-streaming run, streaming run, multi-turn sessions, resource cleanup |
| 2 | `sample2_function_tools.py` | Defining Python functions as tools with `Annotated` type hints, attaching them via `tools=`, automatic JSON schema generation |
| 3 | `sample3_mcp_tools.py` | MCP tool servers (HTTP and stdio transports), mixing MCP tools with function tools in a single agent |
| 4 | `sample4_middleware.py` | Agent and function middleware: logging, input guard, output redaction, tool audit |
| 5 | `sample5_multi_provider.py` | Same Agent + tool running on Foundry, OpenAI, and Ollama by swapping only the client |
| 6 | `sample6_token_metrics.py` | Token usage tracking (input/output/total), cost estimation, cumulative session totals |
| 7 | `sample7_context_provider.py` | Custom ContextProvider for pluggable memory with before_run/after_run hooks |

## Demo flow

Each sample has a dedicated demo guide with ready-to-type prompts, expected outputs,
and talking points. Open the guide alongside DevUI during the demo.

| Sample | Demo Guide | Where |
|--------|------------|-------|
| 1 | [Lifecycle](docs/sample1_lifecycle.md) | DevUI |
| 2 | [Function Tools](docs/sample2_function_tools.md) | DevUI |
| 3 | [MCP Tools](docs/sample3_mcp_tools.md) | DevUI |
| 4 | [Middleware](docs/sample4_middleware.md) | DevUI |
| 5 | [Multi-Provider](docs/sample5_multi_provider.md) | Terminal |
| 6 | [Token Metrics](docs/sample6_token_metrics.md) | DevUI + Terminal |
| 7 | [Memory](docs/sample7_memory.md) | DevUI |
| - | [DevUI Launcher](docs/devui_launcher.md) | Browser |

For a quick overview of each sample, see the summaries below.

### Agent Lifecycle

#### Sample 1: Agent lifecycle

Six phases: create client, instantiate agent, run prompt, stream response,
multi-turn session, cleanup. The `async with` context manager owns the lifecycle.

#### Sample 2: Function tools

Plain Python functions become LLM-callable tools via `Annotated` type hints and docstrings.
Three tools: `get_weather`, `calculate`, `get_time`.

### Open Standards

#### Sample 3: MCP tools

`MCPStreamableHTTPTool` connects to Microsoft Learn's MCP server. MCP tools and function
tools mix in the same `tools=` list.

### Extensibility

#### Sample 4: Middleware

`@agent_middleware` wraps `agent.run()`. `@function_middleware` wraps tool calls.
Middleware can observe, modify, or block the pipeline. Includes input guard (blocks
requests for API keys), output redaction (redacts emails), and tool audit.

#### Sample 5: Multi-provider swap (terminal only)

Same agent, same tool, same prompt on Foundry, OpenAI, and Ollama. Only the client
constructor changes.

#### Sample 7: Pluggable memory

`ContextProvider` with `before_run()`/`after_run()` hooks injects and extracts state.
Preferences persist across conversation turns.

### Enterprise Readiness

#### Sample 6: Token metrics tracking

Access `result.usage_details` to read input, output, and total token counts.
Estimate cost per turn and accumulate totals across a session for budget tracking.

## Architecture overview

```text
                  ┌──────────────────────────┐
                  │      Your Python App     │
                  └────────────┬─────────────┘
                               │
                  ┌────────────▼─────────────┐
                  │    Agent (MAF core)      │
                  │  - instructions          │
                  │  - tools                 │
                  │  - session management    │
                  └────┬───────────┬─────────┘
                       │           │
          ┌────────────▼──┐   ┌────▼─────────────────┐
          │ Function Tools│   │     MCP Tools        │
          │ (Python fns)  │   │ HTTP | Stdio servers │
          └───────────────┘   └──────────────────────┘
                       │
              ┌────────▼────────────┐
              │  FoundryChatClient  │
              │  (or any provider)  │
              └─────────────────────┘
```

## Prerequisites

- Python 3.10+
- An Azure subscription with a [Microsoft Foundry](https://learn.microsoft.com/azure/ai-foundry/)
  project
- A model deployment (e.g., `gpt-4o`) in your Foundry project
- Azure CLI (`az login`) for authentication
- Node.js and npx (only for Sample 3's Playwright MCP tool in the standalone script)

## Installed packages

All packages are listed in `requirements.txt`. Install them with `pip install -r requirements.txt`.

| Package | Purpose |
|---------|---------|
| `agent-framework-core` | MAF core: Agent, sessions, middleware, context providers |
| `agent-framework-foundry` | FoundryChatClient for Azure AI Foundry |
| `agent-framework-openai` | OpenAIChatClient for OpenAI (sample 5) |
| `agent-framework-devui` | DevUI web chat interface |
| `azure-identity` | DefaultAzureCredential for keyless auth |
| `python-dotenv` | Load `.env` file for configuration |
| `mcp` | MCP protocol client for MCPStreamableHTTPTool (sample 3) |
| `opentelemetry-api` | OpenTelemetry tracing API (DevUI instrumentation) |
| `opentelemetry-sdk` | OpenTelemetry SDK for span export (DevUI instrumentation) |


## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.template .env
# Edit .env with your Foundry project endpoint and model deployment name

# 4. Log in to Azure
az login
```

## Running the samples

```bash
# Agent Lifecycle (samples 1-2)
python sample1_agent_lifecycle.py
python sample2_function_tools.py

# Open Standards (sample 3)
python sample3_mcp_tools.py

# Extensibility (samples 4, 5, 7)
python sample4_middleware.py
python sample5_multi_provider.py   # terminal only
python sample7_context_provider.py

# Enterprise Readiness (sample 6)
python sample6_token_metrics.py

# Launch DevUI (all agents in web chat dropdown)
python devui_demo.py
```

## Key API patterns

### Agent lifecycle

```python
client = FoundryChatClient(project_endpoint="...", model="gpt-4o", credential=cred)

async with Agent(client=client, name="MyAgent", instructions="...") as agent:
    result = await agent.run("Hello!")          # non-streaming
    async for chunk in agent.run("Hi", stream=True):  # streaming
        print(chunk.text, end="")
    session = agent.create_session()            # multi-turn memory
    await agent.run("Follow-up", session=session)
# resources released automatically
```

### Function tools

```python
def my_tool(param: Annotated[str, "description"]) -> str:
    """Docstring becomes the tool description the model sees."""
    return "result"

Agent(client=client, tools=[my_tool])
```

### MCP tools

```python
mcp_http = MCPStreamableHTTPTool(name="Docs", url="https://...", load_prompts=False)
mcp_stdio = MCPStdioTool(name="Browser", command="npx", args=["@playwright/mcp@latest"])

Agent(client=client, tools=[mcp_http, mcp_stdio, my_function_tool])
```

### Multi-provider swap

```python
# Same Agent code — swap one line
from agent_framework.foundry import FoundryChatClient
client = FoundryChatClient(credential=cred)         # Azure Foundry

from agent_framework.openai import OpenAIChatClient
client = OpenAIChatClient(api_key="...")              # OpenAI

from agent_framework.ollama import OllamaChatClient
client = OllamaChatClient(model="llama3.1:8b")        # Ollama (local)
```

### Middleware

```python
@agent_middleware
async def my_logger(context, call_next):
    print("before")
    await call_next()
    print("after")

Agent(client=client, middleware=[my_logger])
```

### Context providers

```python
class MyMemory(ContextProvider):
    async def before_run(self, *, agent, session, context, state, **kw):
        context.extend_instructions(self.source_id, "extra context")
    async def after_run(self, *, agent, session, context, state, **kw):
        state["key"] = "extracted value"

Agent(client=client, context_providers=[MyMemory()])
```

### Token metrics

```python
result = await agent.run("Hello")
print(result.usage_details)  # input_tokens, output_tokens, total_tokens
```

## SDK version pinning

These samples target MAF 1.0 GA (`agent-framework-core>=1.2.0`).

## Further reading

- [MAF GitHub repository](https://github.com/microsoft/agent-framework)
- [Official getting-started samples](https://github.com/microsoft/agent-framework/tree/main/python/samples/01-get-started)
- [Deep-dive agent samples](https://github.com/microsoft/agent-framework/tree/main/python/samples/02-agents)
- [Agent Framework documentation](https://learn.microsoft.com/agent-framework/)
