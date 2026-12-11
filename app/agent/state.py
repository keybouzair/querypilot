from __future__ import annotations
from typing import Any, TypedDict

class AgentState(TypedDict, total=False):
    question: str
    schema_context: str
    sql: str
    generated_sql: str
    validation_error: str
    execution_error: str
    repair_hint: str
    date_context: str
    rows: list[dict[str, Any]]
    columns: list[str]
    retries: int
    chart: dict[str, Any]
    insight: str
    error: str
    clarification: str
    latency_ms: float
