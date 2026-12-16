"""
Automated pipeline verification & cross-tool reconciliation suite.

Validates:
1. No duplicate primary keys across all star-schema CSV tables.
2. No missing required fields in cleaned tables.
3. Valid banking value ranges & standardized categorical domains.
4. Python totals == SQLite SQL totals == kpis.json totals (loans, defaults, principal).
5. Referential integrity: every fact_loans row maps to valid dimension rows.
6. Default rate reconciliation across Grade, Income Band, and Purpose.

Prints PASS/FAIL per test case and writes reports/test_results.csv.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "loan_risk.db"
REPORTS_DIR = BASE_DIR / "reports"
SQL_OUT_DIR = REPORTS_DIR / "sql_outputs"


def run_test(name: str, fn) -> dict[str, str]:
    """Execute one validation check and capture PASS/FAIL status."""
    try:
        detail = fn()
        print(f"[PASS] {name}: {detail}")
        return {"test_case": name, "status": "PASS", "details": detail}
    except AssertionError as exc:
        print(f"[FAIL] {name}: {exc}")
        return {"test_case": name, "status": "FAIL", "details": str(exc)}
    except Exception as exc:
        print(f"[FAIL] {name}: Unexpected error: {exc}")
        return {"test_case": name, "status": "FAIL", "details": f"Unexpected error: {exc}"}


def test_no_duplicate_keys() -> str:
    checks = [
        ("dim_borrower.csv", "borrower_key"),
        ("dim_borrower.csv", "borrower_id"),
        ("dim_loan_product.csv", "product_key"),
        ("dim_risk_band.csv", "risk_band_key"),
        ("dim_date.csv", "date_key"),
        ("fact_loans.csv", "loan_id"),
    ]
    for fname, col in checks:
        df = pd.read_csv(CLEAN_DIR / fname)
        dup_count = int(df[col].duplicated().sum())
        assert dup_count == 0, f"{fname} has {dup_count} duplicate values in {col}"
    return "All 6 primary/business key columns are 100% unique"


def test_no_missing_required_fields() -> str:
    tables = [
        "dim_borrower.csv",
        "dim_loan_product.csv",
        "dim_risk_band.csv",
        "dim_date.csv",
        "fact_loans.csv",
    ]
    total_cells_checked = 0
    for fname in tables:
        df = pd.read_csv(CLEAN_DIR / fname)
        nulls = int(df.isna().sum().sum())
        assert nulls == 0, f"{fname} contains {nulls} missing values"
        total_cells_checked += int(df.size)
    return f"Zero missing values across {len(tables)} cleaned tables ({total_cells_checked:,} cells)"


def test_valid_value_ranges() -> str:
    dim_b = pd.read_csv(CLEAN_DIR / "dim_borrower.csv")
    fact = pd.read_csv(CLEAN_DIR / "fact_loans.csv")
    dim_p = pd.read_csv(CLEAN_DIR / "dim_loan_product.csv")

    assert (dim_b["annual_income"] > 0).all(), "Non-positive annual_income detected"
    assert set(dim_b["home_ownership"]).issubset({"RENT", "MORTGAGE", "OWN"}), "Invalid home_ownership"
    assert fact["loan_amount"].between(1000, 40000).all(), "loan_amount outside [1000, 40000]"
    assert fact["interest_rate"].between(4.0, 35.0).all(), "interest_rate outside [4.0, 35.0]"
    assert fact["dti"].between(0.0, 50.0).all(), "dti outside [0.0, 50.0]"
    assert fact["risk_score"].between(0, 100).all(), "risk_score outside [0, 100]"
    assert set(fact["loan_status"]) == {"Fully Paid", "Charged Off", "Current", "Late"}, "Unexpected loan_status"
    assert ((fact["loan_status"] == "Charged Off") == (fact["is_default"] == 1)).all(), "is_default mismatch"
    assert set(dim_p["grade"]).issubset({"A", "B", "C", "D", "E", "F", "G"}), "Invalid grade"
    return "All numeric ranges, status codes, and risk scores satisfy policy constraints"


def test_python_equals_sql_totals() -> str:
    fact = pd.read_csv(CLEAN_DIR / "fact_loans.csv")
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))["portfolio_summary"]
    sql_q1 = pd.read_csv(SQL_OUT_DIR / "q1_overall_reconciliation.csv").iloc[0]

    py_loans = int(len(fact))
    py_defaults = int(fact["is_default"].sum())
    py_funded = round(float(fact["loan_amount"].sum()), 2)
    py_def_prin = round(float(fact.loc[fact["is_default"] == 1, "loan_amount"].sum()), 2)

    assert py_loans == int(sql_q1["total_loans"]) == int(kpis["total_loans"]), "total_loans mismatch"
    assert py_defaults == int(sql_q1["total_defaults"]) == int(kpis["total_defaults"]), "total_defaults mismatch"
    assert abs(py_funded - float(sql_q1["total_funded_amount"])) < 0.01, "total_funded_amount mismatch"
    assert abs(py_funded - float(kpis["total_funded_amount"])) < 0.01, "kpis funded mismatch"
    assert abs(py_def_prin - float(sql_q1["defaulted_principal"])) < 0.01, "defaulted_principal mismatch"

    # Also query SQLite DB directly to confirm DB state
    conn = sqlite3.connect(DB_PATH)
    try:
        db_row = conn.execute("SELECT COUNT(*), SUM(is_default) FROM fact_loans").fetchone()
    finally:
        conn.close()
    assert db_row == (py_loans, py_defaults), f"SQLite live DB mismatch: {db_row}"
    return f"Reconciled loans={py_loans}, defaults={py_defaults}, funded=${py_funded:,.2f} across Python, SQLite, and KPIs"


def test_referential_integrity() -> str:
    fact = pd.read_csv(CLEAN_DIR / "fact_loans.csv")
    dim_b = pd.read_csv(CLEAN_DIR / "dim_borrower.csv")
    dim_p = pd.read_csv(CLEAN_DIR / "dim_loan_product.csv")
    dim_r = pd.read_csv(CLEAN_DIR / "dim_risk_band.csv")
    dim_d = pd.read_csv(CLEAN_DIR / "dim_date.csv")

    assert set(fact["borrower_key"]).issubset(set(dim_b["borrower_key"])), "Orphan borrower_key"
    assert set(fact["product_key"]).issubset(set(dim_p["product_key"])), "Orphan product_key"
    assert set(fact["risk_band_key"]).issubset(set(dim_r["risk_band_key"])), "Orphan risk_band_key"
    assert set(fact["date_key"]).issubset(set(dim_d["date_key"])), "Orphan date_key"
    return "100% of fact_loans rows resolve cleanly to all 4 dimension tables"


def test_segment_default_reconciliation() -> str:
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))

    # Grade reconciliation
    sql_g = pd.read_csv(SQL_OUT_DIR / "q2_default_by_grade.csv").sort_values("grade").reset_index(drop=True)
    py_g = pd.DataFrame(kpis["by_grade"]).sort_values("grade").reset_index(drop=True)
    assert (sql_g["default_count"] == py_g["default_count"]).all(), "Grade default counts differ"
    assert (sql_g["default_rate_pct"] == py_g["default_rate_pct"]).all(), "Grade default rates differ"

    # Income band reconciliation
    sql_i = pd.read_csv(SQL_OUT_DIR / "q3_default_by_income_band.csv").sort_values("income_band").reset_index(drop=True)
    py_i = pd.DataFrame(kpis["by_income_band"]).sort_values("income_band").reset_index(drop=True)
    assert (sql_i["default_count"] == py_i["default_count"]).all(), "Income band default counts differ"
    assert (sql_i["default_rate_pct"] == py_i["default_rate_pct"]).all(), "Income band default rates differ"

    # Purpose reconciliation
    sql_p = pd.read_csv(SQL_OUT_DIR / "q4_default_by_purpose.csv").sort_values("purpose").reset_index(drop=True)
    py_p = pd.DataFrame(kpis["by_purpose"]).sort_values("purpose").reset_index(drop=True)
    assert (sql_p["default_count"] == py_p["default_count"]).all(), "Purpose default counts differ"
    assert (sql_p["default_rate_pct"] == py_p["default_rate_pct"]).all(), "Purpose default rates differ"

    return "Grade, Income Band, and Purpose default counts & rates match 100% between Python and SQL"


def main() -> int:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    tests = [
        ("T1_no_duplicate_keys", test_no_duplicate_keys),
        ("T2_no_missing_required_fields", test_no_missing_required_fields),
        ("T3_valid_value_ranges", test_valid_value_ranges),
        ("T4_python_equals_sql_totals", test_python_equals_sql_totals),
        ("T5_referential_integrity", test_referential_integrity),
        ("T6_segment_default_reconciliation", test_segment_default_reconciliation),
    ]
    results = [run_test(name, fn) for name, fn in tests]
    res_df = pd.DataFrame(results)
    out_csv = REPORTS_DIR / "test_results.csv"
    res_df.to_csv(out_csv, index=False)
    print(f"\nSaved test results -> {out_csv}")
    return 0 if all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
