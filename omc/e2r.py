"""
Explore-Execute-Review (E²R) orchestrator — implemented as a LangGraph StateGraph.

Graph topology:
  START → explore → execute → review ─┐
                       ↑               │  (more tasks)
                       └───────────────┘
                             ↓  (all done)
                            END

Nodes:
  explore  — COO calls ChatAnthropic with structured output to decompose the goal
  execute  — run the current subtask's assigned employee via a ReAct agent
  review   — COO accepts the result, advances current_seq

Conditional edge after review:
  all tasks done → END
  tasks remain   → execute (next ready task)
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel
from typing_extensions import TypedDict

from .container import MODEL, run_employee

if TYPE_CHECKING:
    from .org import Organisation


# ---------------------------------------------------------------------------
# E²R state — fully serialisable TypedDict for LangGraph
# ---------------------------------------------------------------------------

class E2RState(TypedDict):
    goal: str
    subtasks: list[dict]         # populated by explore; immutable after
    results: dict[str, str]      # str(seq) → result text
    current_seq: int             # 1-based index of the task we're running
    all_done: bool


# ---------------------------------------------------------------------------
# Structured output schema for COO decomposition
# ---------------------------------------------------------------------------

class SubtaskPlan(BaseModel):
    seq: int
    description: str
    assignee: str                # must match an employee name exactly
    depends_on: list[int]        # seq numbers that must finish first


class DecompositionPlan(BaseModel):
    subtasks: list[SubtaskPlan]


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

class E2ROrchestrator:
    def __init__(self, org: "Organisation") -> None:
        self.org = org
        self.llm = ChatAnthropic(model=MODEL)
        self.graph = self._build_graph()

    # ------------------------------------------------------------------
    # Graph construction
    # ------------------------------------------------------------------

    def _build_graph(self):
        builder = StateGraph(E2RState)

        builder.add_node("explore", self._node_explore)
        builder.add_node("execute", self._node_execute)
        builder.add_node("review",  self._node_review)

        builder.add_edge(START, "explore")
        builder.add_edge("explore", "execute")
        builder.add_edge("execute", "review")
        builder.add_conditional_edges(
            "review",
            self._route_after_review,
            {"execute": "execute", "__end__": END},
        )

        return builder.compile()

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def run(self, goal: str) -> E2RState:
        initial: E2RState = {
            "goal": goal,
            "subtasks": [],
            "results": {},
            "current_seq": 1,
            "all_done": False,
        }
        _log("CEO", f"Project started: {goal[:80]}")
        return self.graph.invoke(initial)

    # ------------------------------------------------------------------
    # Node: EXPLORE
    # ------------------------------------------------------------------

    def _node_explore(self, state: E2RState) -> dict:
        _log("E2R", "Stage 1 — EXPLORE: COO decomposing goal")
        coo = self.org.get_employee("COO")
        roster = self._roster_str()

        prompt = f"""Decompose this project into 2–3 sequential subtasks.

Available employees:
{roster}

Project: {state['goal']}

Rules:
- "assignee" must exactly match one of the employee names above.
- "depends_on" lists seq numbers that must complete before this task starts.
- Each description must be a complete, self-contained task instruction.
"""
        try:
            structured = self.llm.with_structured_output(DecompositionPlan)
            msgs = [
                SystemMessage(content=coo.talent.system_text() if coo else "You are the COO."),
                HumanMessage(content=prompt),
            ]
            plan: DecompositionPlan = structured.invoke(msgs)
            subtasks = [st.model_dump() for st in plan.subtasks]
            if not subtasks:
                raise ValueError("empty plan")
        except Exception as exc:
            _log("COO", f"Structured decomposition failed ({exc}), using fallback")
            subtasks = self._fallback_subtasks(state["goal"])

        for st in subtasks:
            _log("COO", f"  Task {st['seq']}: '{st['description'][:65]}' → {st['assignee']}")

        return {"subtasks": subtasks, "current_seq": 1}

    # ------------------------------------------------------------------
    # Node: EXECUTE
    # ------------------------------------------------------------------

    def _node_execute(self, state: E2RState) -> dict:
        seq = state["current_seq"]
        subtask = next((s for s in state["subtasks"] if s["seq"] == seq), None)
        if subtask is None:
            _log("E2R", f"No subtask with seq={seq}, marking done")
            return {"all_done": True}

        emp = self.org.find_by_name(subtask["assignee"])
        if emp is None:
            _log("E2R", f"Employee '{subtask['assignee']}' not found, skipping")
            new_results = {**state["results"], str(seq): "ERROR: employee not found"}
            return {"results": new_results}

        _log(emp.name, f"Stage 2 — EXECUTE task {seq}: {subtask['description'][:65]}...")

        # Inject upstream results as context
        dep_parts = []
        for dep_seq in subtask.get("depends_on", []):
            dep_result = state["results"].get(str(dep_seq), "")
            if dep_result:
                dep_parts.append(f"Output from upstream task {dep_seq}:\n{dep_result}")
        context = "\n\n".join(dep_parts)

        tools = self.org.get_tools_for(emp)
        try:
            result = run_employee(
                talent=emp.talent,
                tools=tools,
                task=subtask["description"],
                context=context,
            )
        except Exception as exc:
            result = f"ERROR: {exc}"

        _log(emp.name, f"Completed task {seq}")
        emp.task_history.append(str(seq))

        return {"results": {**state["results"], str(seq): result}}

    # ------------------------------------------------------------------
    # Node: REVIEW
    # ------------------------------------------------------------------

    def _node_review(self, state: E2RState) -> dict:
        seq = state["current_seq"]
        result_preview = state["results"].get(str(seq), "")[:100].replace("\n", " ")
        _log("COO", f"Stage 3 — REVIEW task {seq}: accepted — {result_preview}...")

        next_seq = seq + 1
        all_done = next_seq > len(state["subtasks"])
        return {"current_seq": next_seq, "all_done": all_done}

    # ------------------------------------------------------------------
    # Conditional edge
    # ------------------------------------------------------------------

    def _route_after_review(self, state: E2RState) -> Literal["execute", "__end__"]:
        return "__end__" if state["all_done"] else "execute"

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _roster_str(self) -> str:
        return "\n".join(
            f'  - "{e.name}" ({e.role})'
            for e in self.org.employees.values()
            if e.name not in ("COO", "HR", "EA")
        )

    def _fallback_subtasks(self, goal: str) -> list[dict]:
        r = self.org.find_by_name("Researcher")
        w = self.org.find_by_name("Writer")
        return [
            {
                "seq": 1,
                "description": (
                    "Search GitHub for trending AI agent repositories from the past 7 days. "
                    "Run at least 3 different search queries. Collect repo names, star counts, "
                    "URLs, descriptions, and languages. Save all findings to output/research_data.md."
                ),
                "assignee": r.name if r else "Researcher",
                "depends_on": [],
            },
            {
                "seq": 2,
                "description": (
                    "Read the research data from output/research_data.md and write a polished "
                    "weekly trend summary article. Include an Executive Summary, Key Trends, and "
                    "Top Repositories sections with star counts and full URLs. "
                    "Save the final article to output/trend_report.md."
                ),
                "assignee": w.name if w else "Writer",
                "depends_on": [1],
            },
        ]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _log(actor: str, msg: str) -> None:
    print(f"[{actor:12s}] {msg}")
