import pytest
from app.db.validator import validate_sql

@pytest.mark.parametrize("sql", [
 "SELECT * FROM transactions", "WITH x AS (SELECT * FROM transactions) SELECT * FROM x",
 "SELECT COUNT(*) FROM customers", "SELECT * FROM refunds LIMIT 10",
 "DROP TABLE transactions", "DELETE FROM transactions", "SELECT * FROM secrets",
 "SELECT * FROM transactions; DROP TABLE regions", "SELECT * FROM transactions -- hidden",
 "INSERT INTO transactions VALUES (1)", "UPDATE transactions SET status='x'", "SELECT * FROM transactions /* x */",
 "ALTER TABLE regions ADD COLUMN x TEXT", "TRUNCATE TABLE transactions", "CREATE TABLE x(a INT)",
 "GRANT ALL ON transactions TO public", "COPY transactions TO '/tmp/x'", "VACUUM", "REPLACE INTO regions VALUES (1,'a','b','c')",
 "MERGE INTO transactions USING regions ON 1=1 WHEN MATCHED THEN UPDATE SET status='x'",
 "SELECT * FROM sqlite_master", "PRAGMA table_info(transactions)", "ATTACH DATABASE 'x' AS evil",
 "SELECT * FROM transactions UNION SELECT * FROM secrets", "SELECT * FROM transactions; SELECT * FROM regions",
])
def test_validator_accepts_only_safe_selects(sql):
    result=validate_sql(sql)
    expected = sql in {"SELECT * FROM transactions", "WITH x AS (SELECT * FROM transactions) SELECT * FROM x", "SELECT COUNT(*) FROM customers", "SELECT * FROM refunds LIMIT 10"}
    assert result.ok == expected

def test_limit_added():
    result=validate_sql("SELECT * FROM transactions")
    assert result.ok and "LIMIT 1000" in result.sql.upper()

def test_limit_capped():
    result=validate_sql("SELECT * FROM transactions LIMIT 99999")
    assert result.ok and "1000" in result.sql
