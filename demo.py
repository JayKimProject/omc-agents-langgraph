"""
Demo: GitHub AI Agent Weekly Trends Report (LangGraph edition)
==============================================================

Same goal as the base omc-agents repo — but the E²R orchestrator is now
a LangGraph StateGraph and each employee runs as a LangGraph ReAct agent.

Usage:
  export ANTHROPIC_API_KEY=sk-ant-...
  export GITHUB_TOKEN=ghp_...      # optional
  python demo.py
"""

import os
import sys

from agents import COO_TALENT, EA_TALENT, HR_TALENT, RESEARCHER_TALENT, WRITER_TALENT
from omc import E2ROrchestrator, Organisation
from tools import read_file, search_github_repos, write_file

DIVIDER = "=" * 65

CEO_PROMPT = (
    "Produce a weekly trend summary article of the hottest AI Agent repositories "
    "on GitHub from the past 7 days. Cover diverse aspects: new frameworks, tools, "
    "demos, and research implementations. Include each repository's name, star count, "
    "URL, and a brief description. Identify the top 3 trends emerging from the data. "
    "Save the raw research data to research_data.md and the final polished article "
    "to trend_report.md."
)


def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set.", file=sys.stderr)
        sys.exit(1)

    print(DIVIDER)
    print("  OneManCompany (LangGraph) — GitHub AI Agent Trends Demo")
    print(DIVIDER)

    # ------------------------------------------------------------------
    # Bootstrap the organisation
    # ------------------------------------------------------------------
    org = Organisation()

    org.hire(COO_TALENT)
    org.hire(HR_TALENT)
    org.hire(EA_TALENT)

    # Recruit from Talent Market — pass LangChain @tool objects as tools
    org.hire(RESEARCHER_TALENT, tools=[search_github_repos, write_file])
    org.hire(WRITER_TALENT,     tools=[read_file, write_file])

    print("\n[HR] Team roster:")
    print(org.roster())
    print()

    # ------------------------------------------------------------------
    # Run the E²R LangGraph StateGraph
    # ------------------------------------------------------------------
    orchestrator = E2ROrchestrator(org)
    final_state = orchestrator.run(CEO_PROMPT)

    # ------------------------------------------------------------------
    # Report
    # ------------------------------------------------------------------
    print()
    print(DIVIDER)
    print("  Project complete — final state:")
    print(DIVIDER)
    print(f"  Subtasks executed : {len(final_state['subtasks'])}")
    print(f"  Results collected : {len(final_state['results'])}")

    output_files = sorted(os.listdir("output")) if os.path.isdir("output") else []
    if output_files:
        print(f"  Output files      : {', '.join(output_files)}")

    article_path = os.path.join("output", "trend_report.md")
    if os.path.exists(article_path):
        print()
        print(DIVIDER)
        print("  Trend Report Preview (first 800 chars):")
        print(DIVIDER)
        with open(article_path, encoding="utf-8") as fh:
            preview = fh.read(800)
        print(preview)
        if os.path.getsize(article_path) > 800:
            print("\n...\n[see output/trend_report.md for full article]")
    else:
        print("\n[WARN] trend_report.md not produced — check agent logs above")


if __name__ == "__main__":
    main()
