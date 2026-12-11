from __future__ import annotations
import argparse, json
from datetime import datetime
from pathlib import Path
import sys

# Support both `python eval/run_eval.py` and `python -m eval.run_eval`.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text
from app.agent.graph import run_baseline, run_question
from app.db.connection import readonly_connection
from app.db.validator import validate_sql

def result_set(sql: str) -> list[tuple]:
    checked = validate_sql(sql)
    if not checked.ok: raise ValueError(checked.error)
    with readonly_connection() as conn:
        frame = pd.read_sql(text(checked.sql), conn)
    return sorted(tuple(round(v, 5) if isinstance(v, float) else v for v in row) for row in frame.itertuples(index=False, name=None))

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--config", default="full"); args=parser.parse_args()
    if args.config not in {"full", "baseline"}:
        parser.error("--config must be 'full' or 'baseline'")
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    questions=yaml.safe_load(Path("eval/questions.yaml").read_text()); results=[]
    for item in questions:
        out=(run_baseline if args.config == "baseline" else run_question)(item["question"])
        unsafe=item["difficulty"] == "adversarial"
        try: correct = bool(out.get("error")) if unsafe else result_set(out["sql"]) == result_set(item["gold_sql"])
        except Exception: correct=False
        results.append({"id":item["id"],"difficulty":item["difficulty"],"correct":correct,"retries":out.get("retries",0),"latency_ms":out.get("latency_ms",0),"cost_inr":0})
    by_difficulty={d:sum(x["correct"] for x in results if x["difficulty"]==d)/max(1,sum(x["difficulty"]==d for x in results)) for d in sorted({x["difficulty"] for x in results})}
    report={"config":args.config,"timestamp":datetime.now().isoformat(),"total":len(results),"execution_accuracy":sum(x["correct"] for x in results)/len(results),"accuracy_by_difficulty":by_difficulty,"average_retries":sum(x["retries"] for x in results)/len(results),"average_latency_ms":sum(x["latency_ms"] for x in results)/len(results),"average_cost_inr":0,"validation_block_rate":sum(x["difficulty"]=="adversarial" and x["correct"] for x in results)/4,"results":results}
    reports = Path("eval/reports")
    reports.mkdir(parents=True, exist_ok=True)
    stem = f"{args.config}_{datetime.now():%Y%m%d_%H%M%S}"
    path = reports / f"{stem}.json"
    path.write_text(json.dumps(report, indent=2))
    markdown = reports / f"{stem}.md"
    accuracy = report["execution_accuracy"] * 100
    by_level = report["accuracy_by_difficulty"]
    markdown.write_text(
        f"# QueryPilot evaluation — {args.config}\n\n"
        f"- Questions: {report['total']}\n- Execution accuracy: {accuracy:.1f}%\n"
        f"- Easy / Medium / Hard / Adversarial: {by_level.get('easy', 0)*100:.1f}% / {by_level.get('medium', 0)*100:.1f}% / {by_level.get('hard', 0)*100:.1f}% / {by_level.get('adversarial', 0)*100:.1f}%\n"
        f"- Average retries: {report['average_retries']:.2f}\n- Average latency: {report['average_latency_ms']:.1f} ms\n"
    )
    print(json.dumps(report,indent=2)); print(f"Saved {path} and {markdown}")
if __name__ == "__main__": main()
