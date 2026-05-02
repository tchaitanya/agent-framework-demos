---
title: "Sample 5: Multi-Provider Swap (Terminal Only)"
description: "Demo guide for running the same agent on Foundry, OpenAI, Ollama, and Anthropic by swapping one line"
ms.date: 2026-04-27
ms.topic: tutorial
---

## Pillar

Extensibility

## What this sample teaches

MAF is provider-agnostic. The same `Agent` class, same tool, and same prompt run on
Azure AI Foundry, OpenAI, Ollama, and Anthropic by changing only the client constructor. Zero code
changes to the agent or tool logic.

## Why terminal only

This sample swaps client constructors at startup. That does not translate to DevUI, where
agents are pre-configured. Run this from the terminal to see the four providers side by side.

## How to run

```bash
# Foundry only (default, needs .env)
python sample5_multi_provider.py

# With OpenAI (set OPENAI_API_KEY)
set OPENAI_API_KEY=sk-...
python sample5_multi_provider.py

# With Ollama (needs Ollama running locally)
set OLLAMA_MODEL=llama3.1:8b
python sample5_multi_provider.py

# With Anthropic (set ANTHROPIC_API_KEY)
set ANTHROPIC_API_KEY=sk-ant-...
python sample5_multi_provider.py
```

## Demo script

### Step 1: Run with Foundry

```bash
python sample5_multi_provider.py
```

**What to point out:** The agent runs on your Azure AI Foundry endpoint. It uses
`FoundryChatClient` with `DefaultAzureCredential`.

### Step 2: Show the code

Open [sample5_multi_provider.py](../sample5_multi_provider.py) and highlight the
provider switch:

```python
# Foundry
client = FoundryChatClient(project_endpoint=endpoint, model=model, credential=cred)

# OpenAI (swap one line)
client = OpenAIChatClient(api_key=os.getenv("OPENAI_API_KEY"))

# Ollama (swap one line)
client = OllamaChatClient(model="llama3.1:8b")

# Anthropic (swap one line)
client = AnthropicClient(api_key=os.getenv("ANTHROPIC_API_KEY"))
```

**What to point out:** The `Agent(...)` constructor, the tool definition, and the prompt
stay exactly the same. Only the `client=` argument changes.

### Step 3: Run with OpenAI (if API key available)

```bash
set OPENAI_API_KEY=sk-...
python sample5_multi_provider.py
```

**What to point out:** Same output, different provider. The agent and tool code did not change.

### Step 4: Run with Ollama (if installed)

```bash
set OLLAMA_MODEL=llama3.1:8b
python sample5_multi_provider.py
```

**What to point out:** Running entirely locally with no cloud dependency. Same agent, same tool.

### Step 5: Run with Anthropic (if API key available)

```bash
set ANTHROPIC_API_KEY=sk-ant-...
python sample5_multi_provider.py
```

**What to point out:** Same agent runs on Anthropic's Claude models. Tools, middleware, and streaming all work identically.

## Talking points

- One API, many providers: `FoundryChatClient`, `OpenAIChatClient`, `OllamaChatClient`, `AnthropicClient`.
- Tools, middleware, and context providers work identically across all providers.
- You can start with Ollama for local development, then switch to Foundry for production without changing agent code.
- Anthropic support is available via the `agent-framework-anthropic` package.
