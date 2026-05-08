# omc-agents-langgraph

LangGraph implementation of the **OneManCompany (OMC)** multi-agent framework from:

> *"From Skills to Talent: Organising Heterogeneous Agents as a Real-World Company"*  
> Yu et al., arXiv:2604.22446, Apr 2026

For the base Anthropic SDK version see [omc-agents](https://github.com/JayKimProject/omc-agents).

---

## What's different from the base version

| Concern | `omc-agents` (base) | `omc-agents-langgraph` (this repo) |
|---|---|---|
| **Agent loop** | Custom Anthropic SDK tool-use loop | `langgraph.prebuilt.create_react_agent` |
| **Tools** | JSON schema dicts (Anthropic format) | LangChain `@tool` decorated functions |
| **E²R orchestrator** | Custom Python class | LangGraph `StateGraph` with typed state |
| **COO decomposition** | Regex JSON extraction | `ChatAnthropic.with_structured_output(Pydantic)` |
| **State management** | Mutable Python objects | Immutable `TypedDict` state flowing through graph |

---

## Architecture

```
E2ROrchestrator (StateGraph)
│
├── Node: explore  — COO calls with_structured_output → DecompositionPlan
├── Node: execute  — create_react_agent(llm, tools) for assigned employee  
├── Node: review   — COO accepts result, advances current_seq
└── Conditional edge: more tasks? → execute | done → END
```

Each employee is a `create_react_agent` graph:
```
[LLM call] → [tool execution] → [LLM call] → ... → [final response]
```

### E²R State (TypedDict)

```python
class E2RState(TypedDict):
    goal:        str
    subtasks:    list[dict]       # set by explore; seq, description, assignee, depends_on
    results:     dict[str, str]   # str(seq) → result text
    current_seq: int              # 1-based, advances after each review
    all_done:    bool
```

---

## Demo: GitHub AI Agent Weekly Trends

Same Case Study 1 from the paper — now the entire orchestration runs as a LangGraph graph.

```
CEO prompt
  └─ [StateGraph: explore]  COO → DecompositionPlan (structured output)
  └─ [StateGraph: execute]  Researcher → search_github_repos × N → write_file
  └─ [StateGraph: review]   COO accepts, seq++
  └─ [StateGraph: execute]  Writer → read_file → write_file
  └─ [StateGraph: review]   COO accepts, all_done=True → END
```

### Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# set ANTHROPIC_API_KEY (and optionally GITHUB_TOKEN)
```

### Run

```bash
python demo.py
```

Output in `output/`:
- `research_data.md` — Researcher's collected GitHub data
- `trend_report.md` — Writer's polished weekly trend article

---

## Project structure

```
omc/
  models.py      Talent, Employee data classes
  container.py   LangGraph ReAct agent runner (create_react_agent)
  org.py         Organisation — roster + tool registry
  e2r.py         E²R StateGraph orchestrator
agents/
  founding_team.py   COO, HR, EA
  talent_market.py   Researcher, Writer
tools/
  github_tools.py    @tool: search_github_repos
  file_tools.py      @tool: read_file, write_file
demo.py
```

---

## Paper reference

```bibtex
@article{yu2026omc,
  title   = {From Skills to Talent: Organising Heterogeneous Agents as a Real-World Company},
  author  = {Yu, Zhengxu and Fu, Yu and He, Zhiyuan and Huang, Yuxuan and
             Yiu, Lee Ka and Fang, Meng and Luo, Weilin and Wang, Jun},
  journal = {arXiv preprint arXiv:2604.22446},
  year    = {2026}
}
```
