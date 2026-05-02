"""
Sample 3 - Attaching MCP (Model Context Protocol) Tools to an Agent

Demonstrates how to connect an agent to external tool servers using MCP:

  1. MCPStreamableHTTPTool  – connects to an MCP server over HTTP
     (example: Microsoft Learn docs)
  2. Mixing MCP tools with regular Python function tools in the same agent
  3. Additional MCP tools (Playwright, GitHub, Filesystem, etc.) are included
     as commented-out examples you can enable

Usage:
  1. Copy .env.template to .env and fill in your values.
  2. Run:  python sample3_mcp_tools.py
"""

import asyncio
import os
from typing import Annotated

from dotenv import load_dotenv

from agent_framework import Agent, MCPStreamableHTTPTool, MCPStdioTool
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential


# ── MCP tool factories ────────────────────────────────────────────

def create_mcp_tools() -> list:
    """Build the list of MCP tool connections."""
    return [
        # HTTP-based MCP server – Microsoft Learn documentation
        MCPStreamableHTTPTool(
            name="MicrosoftLearn",
            description="Searches Microsoft Learn official documentation for accurate, up-to-date technical information.",
            url="https://learn.microsoft.com/api/mcp",
            load_prompts=False,  # we only need tools, not prompts
        ),
        # ── More MCP tools you can plug in ────────────────────────
        # Uncomment any of these to add them to the agent.
        # Stdio-based MCP server – Playwright browser automation
        # Requires Node.js + npx on the PATH.
        # MCPStdioTool(
        #     name="Playwright",
        #     description="Provides browser automation capabilities using Playwright for navigating web pages and extracting content.",
        #     command="npx",
        #     args=["-y", "@playwright/mcp@latest"],
        #     load_prompts=False,
        # ),
        #
        # GitHub MCP server – search repos, issues, PRs, code
        # MCPStreamableHTTPTool(
        #     name="GitHub",
        #     description="Search GitHub repositories, issues, pull requests, and code.",
        #     url="https://api.githubcopilot.com/mcp/",
        #     load_prompts=False,
        # ),
        #
        # Filesystem MCP server – read/write local files
        # MCPStdioTool(
        #     name="Filesystem",
        #     description="Read, write, and list files on the local filesystem.",
        #     command="npx",
        #     args=["-y", "@modelcontextprotocol/server-filesystem", os.getcwd()],
        #     load_prompts=False,
        # ),
        #
        # SQLite MCP server – query local SQLite databases
        # MCPStdioTool(
        #     name="SQLite",
        #     description="Run SQL queries against a local SQLite database.",
        #     command="npx",
        #     args=["-y", "@modelcontextprotocol/server-sqlite", "path/to/your.db"],
        #     load_prompts=False,
        # ),
        #
        # Fetch MCP server – retrieve and convert web pages to markdown
        # MCPStdioTool(
        #     name="Fetch",
        #     description="Fetch web pages and convert them to markdown for the agent to read.",
        #     command="npx",
        #     args=["-y", "@modelcontextprotocol/server-fetch"],
        #     load_prompts=False,
        # ),
    ]


# ── A regular Python function tool ────────────────────────────────

def summarize_notes(
    text: Annotated[str, "Raw text to summarize."],
    max_sentences: Annotated[int, "Maximum number of sentences in the summary."] = 3,
) -> str:
    """Summarize the provided text into the requested number of sentences (mock)."""
    sentences = [s.strip() for s in text.split(".") if s.strip()]
    kept = sentences[:max_sentences]
    return ". ".join(kept) + ("." if kept else "")


# ── main ───────────────────────────────────────────────────────────
async def main() -> None:
    load_dotenv(override=False)

    project_endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
    model = os.getenv("FOUNDRY_MODEL_DEPLOYMENT_NAME")

    if not project_endpoint or not model:
        print("ERROR: Set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL_DEPLOYMENT_NAME in .env")
        return

    credential = DefaultAzureCredential()
    client = FoundryChatClient(
        project_endpoint=project_endpoint,
        model=model,
        credential=credential,
    )

    # ── Combine MCP tools + function tools in one agent ───────────
    all_tools = create_mcp_tools() + [summarize_notes]

    async with Agent(
        client=client,
        name="MCPToolAgent",
        instructions=(
            "You are a research assistant. You can search Microsoft Learn docs "
            "and summarize text. Use the right tool for each task."
        ),
        tools=all_tools,
    ) as agent:
        print(f"Agent '{agent.name}' ready with MCP + function tools.\n")

        session = agent.create_session()

        # ── Query 1: Use Microsoft Learn MCP tool ─────────────────
        query1 = "What's new in Azure AI Foundry this month?"
        print(f"User: {query1}")
        print("Agent: ", end="", flush=True)
        stream = agent.run(query1, session=session, stream=True)
        async for chunk in stream:
            if chunk.text:
                print(chunk.text, end="", flush=True)
            # Optionally observe tool invocations in the raw stream
            elif chunk.raw_representation and chunk.raw_representation.raw_representation:
                event = chunk.raw_representation.raw_representation
                if (
                    hasattr(event, "type")
                    and event.type == "response.output_item.done"
                    and hasattr(event, "item")
                    and hasattr(event.item, "name")
                ):
                    args = getattr(event.item, "arguments", None)
                    status = getattr(event.item, "status", None)
                    print(f"\n  [Tool call: {event.item.name}] status={status}")
        print("\n")
        await stream.get_final_response()

        # ── Query 2: Use the local summarize_notes function tool ──
        query2 = (
            "Summarize this text in 2 sentences: "
            "The Microsoft Agent Framework is an open-source SDK for building AI agents. "
            "It supports function tools, MCP tools, and multi-turn sessions. "
            "Agents can be deployed as hosted containers on Microsoft Foundry. "
            "The framework provides streaming responses and session management out of the box."
        )
        print(f"User: {query2}")
        print("Agent: ", end="", flush=True)
        stream = agent.run(query2, session=session, stream=True)
        async for chunk in stream:
            if chunk.text:
                print(chunk.text, end="", flush=True)
        print("\n")
        await stream.get_final_response()

    print("Done – agent context closed, all MCP connections terminated.")


if __name__ == "__main__":
    asyncio.run(main())
