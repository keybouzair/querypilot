from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path

LOG_PATH = Path("query_log.jsonl")


def log_run(state: dict) -> None:
    record = {"timestamp": datetime.now(timezone.utc).isoformat(), "question": state.get("question"), "generated_sql": state.get("generated_sql"), "final_sql": state.get("sql"), "retries": state.get("retries",0), "row_count": len(state.get("rows",[])), "latency_ms": state.get("latency_ms",0), "cost_inr": 0, "success": not bool(state.get("error") or state.get("execution_error") or state.get("validation_error"))}
    with LOG_PATH.open("a", encoding="utf-8") as file: file.write(json.dumps(record, default=str)+"\n")


def recent_runs(limit: int = 50) -> list[dict]:
    if not LOG_PATH.exists():
        return []
    records: list[dict] = []
    for line in LOG_PATH.read_text(encoding="utf-8").splitlines()[-limit:]:
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return list(reversed(records))


def run_metrics(records: list[dict]) -> dict[str, float | int]:
    if not records:
        return {"runs": 0, "success_rate": 0.0, "avg_latency_ms": 0.0, "avg_retries": 0.0}
    return {
        "runs": len(records),
        "success_rate": 100 * sum(bool(item.get("success")) for item in records) / len(records),
        "avg_latency_ms": sum(float(item.get("latency_ms", 0)) for item in records) / len(records),
        "avg_retries": sum(int(item.get("retries", 0)) for item in records) / len(records),
    }
