from __future__ import annotations

import os
from contextlib import contextmanager
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine


def database_url(admin: bool = False) -> str:
    return os.getenv("ADMIN_DATABASE_URL" if admin else "DATABASE_URL", "sqlite:///querypilot.db")


def get_engine(admin: bool = False) -> Engine:
    return create_engine(database_url(admin), pool_pre_ping=True)


def ensure_local_database() -> bool:
    """Seed SQLite on first run so `streamlit run` works without a separate step.

    Postgres is deliberately not auto-seeded: it is expected to be provisioned
    with the dedicated admin connection described in the README.
    """
    url = database_url(admin=True)
    if not url.startswith("sqlite"):
        return False
    if inspect(create_engine(url)).has_table("transactions"):
        return False
    from scripts.seed_data import seed
    seed()
    return True


@contextmanager
def readonly_connection():
    """Return a connection with a per-statement timeout where supported."""
    engine = get_engine()
    with engine.connect() as connection:
        if engine.dialect.name == "postgresql":
            timeout = int(os.getenv("STATEMENT_TIMEOUT_MS", "10000"))
            connection.execute(text(f"SET statement_timeout = {timeout}"))
            connection.execute(text("SET TRANSACTION READ ONLY"))
        yield connection
