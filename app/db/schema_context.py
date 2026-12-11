from __future__ import annotations

from pathlib import Path
from sqlalchemy import text

from app.db.connection import readonly_connection

SCHEMA_NOTES = Path("schema/schema_notes.md")


def schema_context(question: str) -> str:
    """Small, relevant context: notes plus a few samples from named/relevant tables."""
    notes = SCHEMA_NOTES.read_text() if SCHEMA_NOTES.exists() else ""
    keywords = {"transaction": "transactions", "payment": "transactions", "refund": "refunds", "merchant": "merchants", "customer": "customers", "region": "regions", "zone": "regions"}
    tables = {table for word, table in keywords.items() if word in question.lower()} or {"transactions", "merchants", "regions"}
    samples: list[str] = []
    try:
        with readonly_connection() as conn:
            for table in sorted(tables)[:3]:
                rows = conn.execute(text(f"SELECT * FROM {table} LIMIT 2")).mappings().all()
                samples.append(f"{table} samples: {list(map(dict, rows))}")
    except Exception:
        samples.append("Sample rows unavailable; use documented schema.")
    return notes + "\n\n" + "\n".join(samples)
