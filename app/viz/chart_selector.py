from __future__ import annotations
from typing import Any
import pandas as pd
import plotly.express as px

def choose_chart(rows: list[dict[str, Any]], columns: list[str]) -> dict[str, Any]:
    if not rows: return {"type": "empty", "x": None, "y": None}
    numeric = [c for c in columns if isinstance(rows[0].get(c), (int, float))]
    dimensions = [c for c in columns if c not in numeric]
    if len(rows) == 1 and numeric and not dimensions: return {"type": "metric", "x": None, "y": numeric[0]}
    x, y = (dimensions[0] if dimensions else columns[0]), (numeric[0] if numeric else columns[-1])
    chart_type = "line" if any(token in x.lower() for token in ("date", "month", "week", "day")) else "bar"
    if len(rows) <= 5 and any(token in x.lower() for token in ("share", "category", "method")): chart_type = "pie"
    return {"type": chart_type, "x": x, "y": y}

def render_chart(rows, chart):
    df = pd.DataFrame(rows)
    if chart["type"] == "line": return px.line(df, x=chart["x"], y=chart["y"], markers=True)
    if chart["type"] == "pie": return px.pie(df, names=chart["x"], values=chart["y"])
    return px.bar(df, x=chart["x"], y=chart["y"])
