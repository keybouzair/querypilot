from __future__ import annotations
from langgraph.graph import END, START, StateGraph
from app.agent.state import AgentState
from app.agent.nodes import core
from app.viz.chart_selector import choose_chart
from app.logging.query_log import log_run

def _after_understand(s): return END if s.get("clarification") else ("log_run" if s.get("error") else "retrieve_schema_context")
def _after_generate(s): return "log_run" if s.get("error") else "validate_sql"
def _after_validate(s): return "repair_sql" if s.get("validation_error") else "execute_sql"
def _after_execute(s): return "repair_sql" if s.get("execution_error") and s.get("retries", 0) < 3 else ("log_run" if s.get("execution_error") else "build_chart")
def _after_repair(s): return "log_run" if s.get("retries", 0) >= 3 else "generate_sql"
def build_chart(s): return {"chart": choose_chart(s.get("rows", []), s.get("columns", []))}
def write_insight(s):
    rows, cols = s.get("rows", []), s.get("columns", [])
    if not rows: return {"insight": "No matching records were returned."}
    numeric = next((c for c in cols if isinstance(rows[0].get(c), (int, float))), None)
    return {"insight": f"The query returned {len(rows):,} rows. The first reported {numeric or 'value'} is {rows[0].get(numeric) if numeric else 'available in the table'}; use the chart to compare the full result."}
def log(s): log_run(s); return {}

def build_graph():
    g = StateGraph(AgentState)
    for name, fn in [("understand_question",core.understand_question),("retrieve_schema_context",core.retrieve_schema_context),("generate_sql",core.generate),("validate_sql",core.validate),("execute_sql",core.execute),("repair_sql",core.repair),("build_chart",build_chart),("write_insight",write_insight),("log_run",log)]: g.add_node(name, fn)
    g.add_edge(START,"understand_question"); g.add_conditional_edges("understand_question",_after_understand)
    g.add_edge("retrieve_schema_context","generate_sql"); g.add_conditional_edges("generate_sql", _after_generate); g.add_conditional_edges("validate_sql",_after_validate)
    g.add_conditional_edges("execute_sql",_after_execute); g.add_conditional_edges("repair_sql",_after_repair)
    g.add_edge("build_chart","write_insight"); g.add_edge("write_insight","log_run"); g.add_edge("log_run",END)
    return g.compile()

def run_question(question: str) -> AgentState: return build_graph().invoke({"question": question})


def run_baseline(question: str) -> AgentState:
    """Minimal comparison configuration: no schema context and no repair loop."""
    state: AgentState = {"question": question, "retries": 0}
    state.update(core.understand_question(state))
    if state.get("error"):
        return state
    state["schema_context"] = ""
    state.update(core.generate(state))
    state.update(core.validate(state))
    if state.get("validation_error"):
        return state
    state.update(core.execute(state))
    return state
