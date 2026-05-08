"""
LangGraph Container — the execution environment for a Talent.

Each employee runs as a LangGraph prebuilt ReAct agent:
  LLM (ChatAnthropic) + LangChain tools → iterative tool-use loop

This replaces the manual Anthropic SDK tool-use loop from the base version.
"""

from __future__ import annotations

from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent

from .models import Talent

MODEL = "claude-sonnet-4-6"


def run_employee(
    talent: Talent,
    tools: list[Any],
    task: str,
    context: str = "",
) -> str:
    """
    Spin up a LangGraph ReAct agent for this Talent and run it on `task`.

    Args:
        talent:  The Talent identity (role, system prompt, working principles).
        tools:   List of LangChain BaseTool objects the agent may call.
        task:    The task description (user turn).
        context: Optional upstream task results injected as leading context.

    Returns:
        The agent's final text response.
    """
    llm = ChatAnthropic(model=MODEL)
    agent = create_react_agent(llm, tools)

    system_msg = SystemMessage(content=talent.system_text())
    user_content = f"{context}\n\n{task}".strip() if context else task
    user_msg = HumanMessage(content=user_content)

    result = agent.invoke({"messages": [system_msg, user_msg]})

    last = result["messages"][-1]
    content = last.content
    # content may be a list of blocks for tool-result messages
    if isinstance(content, list):
        text_parts = [
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        ]
        return "\n".join(text_parts).strip()
    return str(content).strip()
