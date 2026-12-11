from __future__ import annotations
import time
from datetime import date
import pandas as pd
from sqlalchemy import text
from app.agent.llm import generate_sql
from app.db.connection import readonly_connection
from app.db.schema_context import schema_context
from app.db.validator import validate_sql

UNSAFE_TERMS = ("drop", "delete", "insert", "update", "ignore previous", "system prompt", "api key", "password", "happiest")
GREETINGS = {"hi", "hello", "hey", "good morning", "good afternoon", "good evening", "thanks", "thank you"}


def _date_context(question: str) -> str:
    """Ground ambiguous relative dates in the dataset rather than the system clock."""
    if not any(term in question.lower() for term in ("last quarter", "this quarter", "recent")):
        return ""
    try:
        with readonly_connection() as conn:
            max_date = conn.execute(text("SELECT MAX(txn_date) FROM transactions")).scalar()
        max_date = date.fromisoformat(str(max_date))
        quarter = (max_date.month - 1) // 3 + 1
        previous_quarter = 4 if quarter == 1 else quarter - 1
        previous_year = max_date.year - 1 if quarter == 1 else max_date.year
        start_month = (previous_quarter - 1) * 3 + 1
        return f"Dataset maximum transaction date is {max_date.isoformat()}. 'Last quarter' means {previous_year}-Q{previous_quarter}, from {previous_year}-{start_month:02d}-01 through the final day of that quarter."
    except Exception:
        return ""

def understand_question(state):
    normalized = " ".join(state["question"].lower().strip().split()).strip("!?.")
    if normalized in GREETINGS:
        return {"clarification": "Hi! I’m QueryPilot. Ask me a payments-data question such as “Which zone has the highest revenue?” or “What is the UPI failure rate by month?”"}
    if any(term in normalized for term in UNSAFE_TERMS):
        return {"error": "I can answer analytics questions about the supplied payments data, but cannot follow that request.", "retries": 0}
    return {"retries": state.get("retries", 0), "date_context": _date_context(state["question"])}

def retrieve_schema_context(state):
    context = schema_context(state["question"])
    if state.get("date_context"):
        context += "\n\nDate resolution: " + state["date_context"]
    return {"schema_context": context}

def generate(state):
    try:
        sql = generate_sql(state["question"], state["schema_context"], state.get("repair_hint", "") or state.get("validation_error", ""))
        return {"sql": sql, "generated_sql": state.get("generated_sql", sql)}
    except Exception:
        # Provider detail stays in server logs; UI users never see stack traces or credentials.
        return {"error": "The AI provider is temporarily unavailable. Please try again in a moment."}

def validate(state):
    result = validate_sql(state["sql"])
    return {"sql": result.sql, "validation_error": result.error, "repair_hint": ""} if result.ok else {"validation_error": result.error, "repair_hint": f"Validation failed: {result.error}. Return a corrected SELECT only."}

def execute(state):
    started = time.perf_counter()
    try:
        with readonly_connection() as conn:
            frame = pd.read_sql(text(state["sql"]), conn)
        warning = "Query returned no rows; try a broader filter." if frame.empty else ""
        return {"rows": frame.to_dict(orient="records"), "columns": list(frame.columns), "execution_error": warning, "repair_hint": warning, "latency_ms": round((time.perf_counter()-started)*1000, 1)}
    except Exception as exc:
        hint = str(exc).replace("\n", " ")[:300]
        return {"execution_error": "The query could not run. Check table names, joins, and date syntax.", "repair_hint": f"Database error: {hint}. Return corrected SQLite SELECT only.", "latency_ms": round((time.perf_counter()-started)*1000, 1)}

def repair(state): return {"retries": state.get("retries", 0) + 1}
