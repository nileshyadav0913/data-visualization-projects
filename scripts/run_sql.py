"""
Create SQLite database from sql/schema.sql, load cleaned star-schema CSVs,
execute every named query in sql/queries.sql, and export results to CSV.

Outputs:
    data/loan_risk.db
    reports/sql_outputs/<query_name>.csv
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "loan_risk.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"
QUERIES_PATH = BASE_DIR / "sql" / "queries.sql"
SQL_OUT_DIR = BASE_DIR / "reports" / "sql_outputs"


TABLE_LOAD_ORDER = [
    ("dim_borrower", CLEAN_DIR / "dim_borrower.csv"),
    ("dim_loan_product", CLEAN_DIR / "dim_loan_product.csv"),
    ("dim_risk_band", CLEAN_DIR / "dim_risk_band.csv"),
    ("dim_date", CLEAN_DIR / "dim_date.csv"),
    ("fact_loans", CLEAN_DIR / "fact_loans.csv"),
]


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split sql/queries.sql into (query_name, sql_statement) pairs."""
    pattern = re.compile(r"^--\s*@name:\s*([A-Za-z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries: list[tuple[str, str]] = []
    for idx, m in enumerate(matches):
        name = m.group(1)
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(sql_text)
        stmt = sql_text[start:end].strip().rstrip(";")
        if stmt:
            queries.append((name, stmt))
    return queries


def main() -> None:
    SQL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        for table_name, csv_path in TABLE_LOAD_ORDER:
            df = pd.read_csv(csv_path)
            df.to_sql(table_name, conn, if_exists="append", index=False)
            print(f"Loaded {len(df):>5} rows into {table_name}")

        queries = parse_named_queries(QUERIES_PATH.read_text(encoding="utf-8"))
        for q_name, q_sql in queries:
            res_df = pd.read_sql_query(q_sql, conn)
            out_path = SQL_OUT_DIR / f"{q_name}.csv"
            res_df.to_csv(out_path, index=False)
            print(f"Executed {q_name} ({len(res_df)} rows) -> {out_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
