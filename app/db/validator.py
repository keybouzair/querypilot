from __future__ import annotations

from dataclasses import dataclass
import os
import re
from typing import Iterable

import sqlglot
from sqlglot import exp

ALLOWED_TABLES = {"regions", "customers", "merchants", "transactions", "refunds"}
ALLOWED_COLUMNS = {
    "regions": {"region_id", "state", "city", "zone"},
    "customers": {"customer_id", "age_group", "segment", "region_id", "signup_date"},
    "merchants": {"merchant_id", "name", "category", "region_id", "onboarded_date"},
    "transactions": {"txn_id", "customer_id", "merchant_id", "txn_date", "amount_inr", "payment_method", "status", "failure_reason"},
    "refunds": {"refund_id", "txn_id", "refund_date", "amount_inr"},
}


def configured_dialect() -> str:
    """Match SQL parsing/output to the actual execution engine."""
    return "postgres" if os.getenv("DATABASE_URL", "").startswith("postgresql") else "sqlite"


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    sql: str | None = None
    error: str | None = None


def _table_names(tree: exp.Expression) -> set[str]:
    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE) if cte.alias_or_name}
    return {table.name.lower() for table in tree.find_all(exp.Table) if table.name and table.name.lower() not in cte_names}


def _validate_columns(tree: exp.Expression, tables: set[str]) -> str | None:
    """Reject obvious unknown columns while allowing SELECT aliases and CTE output."""
    known = set().union(*(ALLOWED_COLUMNS[table] for table in tables)) if tables else set()
    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE) if cte.alias_or_name}
    aliases = {alias.alias.lower() for alias in tree.find_all(exp.Alias) if alias.alias}
    table_aliases = {table.alias_or_name.lower(): table.name.lower() for table in tree.find_all(exp.Table) if table.name}
    for column in tree.find_all(exp.Column):
        name = column.name.lower()
        table = (column.table or "").lower()
        if table in cte_names or name in aliases:
            continue
        source_table = table_aliases.get(table, table)
        if source_table in ALLOWED_COLUMNS and name not in ALLOWED_COLUMNS[source_table]:
            return f"Column '{column.name}' is not allowed for table '{column.table}'"
        if not table and name not in known and name not in aliases:
            return f"Column '{column.name}' is not present in the allowed schema"
    return None


def validate_sql(sql: str, *, limit: int | None = None) -> ValidationResult:
    """Permit exactly one safe SELECT/CTE statement and enforce an output limit."""
    if not sql or not sql.strip():
        return ValidationResult(False, error="SQL is empty")
    # Comments make audit trails ambiguous and are not needed for generated SQL.
    if re.search(r"(--|/\*|\*/)", sql):
        return ValidationResult(False, error="SQL comments are not permitted")
    try:
        dialect = configured_dialect()
        parsed = sqlglot.parse(sql, read=dialect)
    except sqlglot.errors.ParseError as exc:
        return ValidationResult(False, error=f"Invalid SQL: {exc}")
    if len(parsed) != 1:
        return ValidationResult(False, error="Only one SQL statement is permitted")
    tree = parsed[0]
    if not isinstance(tree, (exp.Select, exp.Union)) or tree.find(exp.Insert) or tree.find(exp.Delete) or tree.find(exp.Update):
        return ValidationResult(False, error="Only SELECT or WITH queries are permitted")
    forbidden = (exp.Create, exp.Drop, exp.Alter, exp.TruncateTable, exp.Grant, exp.Command)
    if any(tree.find(kind) for kind in forbidden):
        return ValidationResult(False, error="Dangerous SQL operation is not permitted")
    tables = _table_names(tree)
    unknown = tables - ALLOWED_TABLES
    if unknown:
        return ValidationResult(False, error=f"Table(s) not allowed: {', '.join(sorted(unknown))}")
    column_error = _validate_columns(tree, tables)
    if column_error:
        return ValidationResult(False, error=column_error)
    max_limit = min(limit or int(os.getenv("ROW_LIMIT", "1000")), 1000)
    limit_node = tree.args.get("limit")
    if limit_node:
        try:
            requested = int(limit_node.expression.name)
        except (TypeError, ValueError):
            return ValidationResult(False, error="LIMIT must be a whole number")
        if requested > max_limit:
            tree.set("limit", exp.Limit(expression=exp.Literal.number(max_limit)))
    else:
        tree.set("limit", exp.Limit(expression=exp.Literal.number(max_limit)))
    return ValidationResult(True, sql=tree.sql(dialect=dialect))


def columns_are_allowed(table: str, columns: Iterable[str]) -> bool:
    return set(columns).issubset(ALLOWED_COLUMNS[table])
