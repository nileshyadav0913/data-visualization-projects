"""
Clean raw banking loan data, enforce feature checks, build Star Schema tables,
and record every transformation in reports/data_quality_log.csv.

Inputs:
    data/raw/raw_borrowers.csv
    data/raw/raw_loans.csv

Outputs:
    data/clean/dim_borrower.csv
    data/clean/dim_loan_product.csv
    data/clean/dim_risk_band.csv
    data/clean/dim_date.csv
    data/clean/fact_loans.csv
    data/clean/loans_clean.csv
    reports/data_quality_log.csv
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"

POLICY_MAX_LOAN = 40000.0
POLICY_MIN_LOAN = 1000.0

STATUS_MAP = {
    "charged off": "Charged Off",
    "charged_off": "Charged Off",
    "chg off": "Charged Off",
    "default": "Charged Off",
    "co": "Charged Off",
    "fully paid": "Fully Paid",
    "fullypaid": "Fully Paid",
    "paid": "Fully Paid",
    "fp": "Fully Paid",
    "current": "Current",
    "curr": "Current",
    "active": "Current",
    "late": "Late",
    "30+ dpd": "Late",
    "late (31-120 days)": "Late",
}

GRADE_POINTS = {"A": 10, "B": 22, "C": 36, "D": 50, "E": 65, "F": 80, "G": 92}


def assign_income_band(income: float) -> str:
    """Categorize annual income into four banking segments."""
    if income < 40000:
        return "Low (<40k)"
    if income < 75000:
        return "Lower-Middle (40k-75k)"
    if income < 120000:
        return "Upper-Middle (75k-120k)"
    return "High (>=120k)"


def compute_risk_score(grade: str, dti: float, income_band: str) -> int:
    """Compute composite credit risk score (0-100) from grade, DTI, and income band."""
    score = GRADE_POINTS[grade]
    if dti >= 25.0:
        score += 10
    elif dti >= 18.0:
        score += 5

    if income_band == "Low (<40k)":
        score += 8
    elif income_band == "Lower-Middle (40k-75k)":
        score += 3
    elif income_band == "High (>=120k)":
        score -= 5
    return int(np.clip(score, 0, 100))


def assign_risk_band(score: int) -> tuple[int, str]:
    """Map composite risk score to (risk_band_key, risk_band_label)."""
    if score < 28:
        return 1, "Low Risk"
    if score < 48:
        return 2, "Moderate Risk"
    if score < 68:
        return 3, "Elevated Risk"
    return 4, "High Risk"


def parse_mixed_date(series: pd.Series) -> tuple[pd.Series, int]:
    """Standardize ISO, slash, and DD-MM-YYYY date strings to YYYY-MM-DD."""
    iso_mask = series.astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")
    non_iso_count = int((~iso_mask).sum())

    parsed = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    slash_mask = parsed.isna()
    if slash_mask.any():
        parsed.loc[slash_mask] = pd.to_datetime(series.loc[slash_mask], format="%Y/%m/%d", errors="coerce")
    dmy_mask = parsed.isna()
    if dmy_mask.any():
        parsed.loc[dmy_mask] = pd.to_datetime(series.loc[dmy_mask], format="%d-%m-%Y", errors="coerce")
    return parsed, non_iso_count


def clean_borrowers(raw_b: pd.DataFrame, dq_log: list[dict[str, object]]) -> pd.DataFrame:
    """Deduplicate and clean borrower dimension attributes without silently dropping records."""
    df = raw_b.copy()

    # 1. Duplicate borrower records
    before_rows = len(df)
    df = df.drop_duplicates(subset=["borrower_id"], keep="first").reset_index(drop=True)
    dq_log.append(
        {
            "issue": "Duplicate borrower_id rows",
            "rule_applied": "Keep first occurrence per borrower_id and remove exact duplicates",
            "rows_affected": int(before_rows - len(df)),
        }
    )

    # 2. Region text standardization
    clean_region = df["region"].astype(str).str.strip().str.title()
    region_changed = int((clean_region != df["region"].astype(str)).sum())
    df["region"] = clean_region
    dq_log.append(
        {
            "issue": "Inconsistent region casing/whitespace",
            "rule_applied": "Trim whitespace and convert region to Title Case",
            "rows_affected": region_changed,
        }
    )

    # 3. Home ownership standardization
    trimmed_home = df["home_ownership"].astype(str).str.strip().str.upper()
    valid_homes = {"RENT", "MORTGAGE", "OWN"}
    other_home_mask = ~trimmed_home.isin(valid_homes)
    cleaned_home = trimmed_home.where(~other_home_mask, "RENT")
    home_changed = int((cleaned_home != df["home_ownership"].astype(str)).sum())
    df["home_ownership"] = cleaned_home
    dq_log.append(
        {
            "issue": "Inconsistent home_ownership text and OTHER category",
            "rule_applied": "Trim, uppercase, and map non-standard OTHER values to RENT mode",
            "rows_affected": home_changed,
        }
    )

    # 4. Missing and invalid annual_income
    missing_inc_mask = df["annual_income"].isna()
    invalid_inc_mask = df["annual_income"].notna() & (df["annual_income"] <= 0)
    missing_count = int(missing_inc_mask.sum())
    invalid_count = int(invalid_inc_mask.sum())

    valid_incomes = df.loc[~(missing_inc_mask | invalid_inc_mask)]
    group_medians = valid_incomes.groupby(["region", "home_ownership"])["annual_income"].median()
    global_median = float(valid_incomes["annual_income"].median())

    df["income_imputed_flag"] = 0
    bad_inc_mask = missing_inc_mask | invalid_inc_mask
    for idx in df.index[bad_inc_mask]:
        key = (df.at[idx, "region"], df.at[idx, "home_ownership"])
        df.at[idx, "annual_income"] = round(float(group_medians.get(key, global_median)), 2)
        df.at[idx, "income_imputed_flag"] = 1

    dq_log.append(
        {
            "issue": "Missing annual_income (NaN/blank)",
            "rule_applied": "Impute with median annual_income by (region, home_ownership) and set income_imputed_flag=1",
            "rows_affected": missing_count,
        }
    )
    dq_log.append(
        {
            "issue": "Invalid non-positive annual_income (<= 0)",
            "rule_applied": "Replace <=0 income with median annual_income by (region, home_ownership) and flag",
            "rows_affected": invalid_count,
        }
    )

    df["income_band"] = df["annual_income"].apply(assign_income_band)
    df = df.sort_values("borrower_id").reset_index(drop=True)
    df.insert(0, "borrower_key", range(1, len(df) + 1))
    return df


def clean_loans(
    raw_l: pd.DataFrame, dim_borrower: pd.DataFrame, dq_log: list[dict[str, object]]
) -> pd.DataFrame:
    """Clean loan facts, standardize status codes, cap extreme amounts, and enrich keys."""
    df = raw_l.copy()

    # 1. Duplicate loan_id rows
    before_rows = len(df)
    df = df.drop_duplicates(subset=["loan_id"], keep="first").reset_index(drop=True)
    dq_log.append(
        {
            "issue": "Duplicate loan_id rows",
            "rule_applied": "Keep first occurrence per loan_id and remove exact duplicates",
            "rows_affected": int(before_rows - len(df)),
        }
    )

    # 2. Standardize grade & sub_grade
    clean_grade = df["grade"].astype(str).str.strip().str.upper()
    grade_changed = int((clean_grade != df["grade"].astype(str)).sum())
    df["grade"] = clean_grade
    df["sub_grade"] = df["sub_grade"].astype(str).str.strip().str.upper()
    dq_log.append(
        {
            "issue": "Inconsistent grade casing/whitespace",
            "rule_applied": "Trim whitespace and uppercase grade codes (A-G)",
            "rows_affected": grade_changed,
        }
    )

    # 3. Standardize purpose
    clean_purpose = df["purpose"].astype(str).str.strip().str.lower().str.replace(" ", "_", regex=False)
    purpose_changed = int((clean_purpose != df["purpose"].astype(str)).sum())
    df["purpose"] = clean_purpose
    dq_log.append(
        {
            "issue": "Inconsistent loan purpose formatting",
            "rule_applied": "Trim whitespace, lowercase, and replace spaces with underscores",
            "rows_affected": purpose_changed,
        }
    )

    # 4. Standardize inconsistent loan_status codes
    raw_status = df["loan_status"].astype(str)
    normalized_key = raw_status.str.strip().str.lower()
    mapped_status = normalized_key.map(STATUS_MAP)
    unmapped = mapped_status.isna()
    if unmapped.any():
        raise ValueError(f"Unmapped loan_status codes encountered: {raw_status[unmapped].unique().tolist()}")
    status_changed = int((mapped_status != raw_status).sum())
    df["loan_status"] = mapped_status
    df["is_default"] = (df["loan_status"] == "Charged Off").astype(int)
    dq_log.append(
        {
            "issue": "Inconsistent loan_status codes (default/CO/FP/PAID/CURR/whitespace)",
            "rule_applied": "Map all status variants to canonical {Fully Paid, Charged Off, Current, Late}",
            "rows_affected": status_changed,
        }
    )

    # 5. Parse mixed issue_date formats
    parsed_dates, non_iso_count = parse_mixed_date(df["issue_date"])
    if parsed_dates.isna().any():
        raise ValueError("Some issue_date values could not be parsed.")
    df["issue_date_dt"] = parsed_dates
    df["issue_date"] = parsed_dates.dt.strftime("%Y-%m-%d")
    dq_log.append(
        {
            "issue": "Non-ISO issue_date formats (YYYY/MM/DD or DD-MM-YYYY)",
            "rule_applied": "Parse multi-format dates and standardize to ISO YYYY-MM-DD",
            "rows_affected": non_iso_count,
        }
    )

    # 6. Extreme & invalid loan_amount values
    df["amount_outlier_flag"] = 0
    neg_amt_mask = df["loan_amount"] < 0
    zero_amt_mask = df["loan_amount"] == 0
    extreme_amt_mask = df["loan_amount"] > 50000.0

    neg_count = int(neg_amt_mask.sum())
    zero_count = int(zero_amt_mask.sum())
    extreme_count = int(extreme_amt_mask.sum())

    valid_amt_mask = (df["loan_amount"] >= POLICY_MIN_LOAN) & (df["loan_amount"] <= POLICY_MAX_LOAN)
    grade_amt_medians = df.loc[valid_amt_mask].groupby("grade")["loan_amount"].median()

    # Negative -> absolute value clipped to policy range
    df.loc[neg_amt_mask, "loan_amount"] = (
        df.loc[neg_amt_mask, "loan_amount"].abs().clip(POLICY_MIN_LOAN, POLICY_MAX_LOAN)
    )
    df.loc[neg_amt_mask, "amount_outlier_flag"] = 1

    # Zero -> impute by grade median
    for idx in df.index[zero_amt_mask]:
        df.at[idx, "loan_amount"] = round(float(grade_amt_medians[df.at[idx, "grade"]]), 2)
        df.at[idx, "amount_outlier_flag"] = 1

    # Extreme (> 50k) -> winsorize/cap at policy ceiling ($40,000)
    df.loc[extreme_amt_mask, "loan_amount"] = POLICY_MAX_LOAN
    df.loc[extreme_amt_mask, "amount_outlier_flag"] = 1

    dq_log.append(
        {
            "issue": "Negative loan_amount values",
            "rule_applied": "Convert negative amounts via abs() bounded to [1000, 40000] and flag outlier",
            "rows_affected": neg_count,
        }
    )
    dq_log.append(
        {
            "issue": "Zero loan_amount values",
            "rule_applied": "Impute zero loan_amount with median loan_amount by grade and flag outlier",
            "rows_affected": zero_count,
        }
    )
    dq_log.append(
        {
            "issue": "Extreme loan_amount outliers (> $50,000)",
            "rule_applied": "Cap extreme loan amounts at $40,000 policy ceiling and set amount_outlier_flag=1",
            "rows_affected": extreme_count,
        }
    )

    # 7. Invalid / missing interest_rate
    bad_rate_mask = df["interest_rate"].isna() | (df["interest_rate"] < 4.0) | (df["interest_rate"] > 35.0)
    bad_rate_count = int(bad_rate_mask.sum())
    grade_rate_medians = df.loc[~bad_rate_mask].groupby("grade")["interest_rate"].median()
    for idx in df.index[bad_rate_mask]:
        df.at[idx, "interest_rate"] = round(float(grade_rate_medians[df.at[idx, "grade"]]), 2)
    dq_log.append(
        {
            "issue": "Missing or out-of-range interest_rate (<4% or >35%)",
            "rule_applied": "Impute invalid interest rates using median interest_rate by grade",
            "rows_affected": bad_rate_count,
        }
    )

    # 8. Out-of-range DTI
    bad_dti_mask = df["dti"].isna() | (df["dti"] < 0.0) | (df["dti"] > 50.0)
    bad_dti_count = int(bad_dti_mask.sum())
    grade_dti_medians = df.loc[~bad_dti_mask].groupby("grade")["dti"].median()
    for idx in df.index[bad_dti_mask]:
        df.at[idx, "dti"] = round(float(grade_dti_medians[df.at[idx, "grade"]]), 2)
    dq_log.append(
        {
            "issue": "Out-of-range DTI (<0% or >50%)",
            "rule_applied": "Impute out-of-range DTI values with median DTI by grade",
            "rows_affected": bad_dti_count,
        }
    )

    # Recompute installment for any adjusted loan_amount or interest_rate rows
    recalc_mask = (df["amount_outlier_flag"] == 1) | bad_rate_mask
    if recalc_mask.any():
        r = (df.loc[recalc_mask, "interest_rate"] / 100.0) / 12.0
        n = df.loc[recalc_mask, "term_months"]
        p = df.loc[recalc_mask, "loan_amount"]
        df.loc[recalc_mask, "installment"] = np.round(p * (r * (1 + r) ** n) / ((1 + r) ** n - 1), 2)

    # Join borrower attributes for risk scoring & foreign key mapping
    b_lookup = dim_borrower.set_index("borrower_id")[["borrower_key", "income_band"]]
    df["borrower_key"] = df["borrower_id"].map(b_lookup["borrower_key"])
    df["income_band"] = df["borrower_id"].map(b_lookup["income_band"])
    if df["borrower_key"].isna().any():
        raise ValueError("Orphan borrower_id found in loan facts.")

    df["risk_score"] = [
        compute_risk_score(g, d, ib) for g, d, ib in zip(df["grade"], df["dti"], df["income_band"])
    ]
    risk_mapped = [assign_risk_band(s) for s in df["risk_score"]]
    df["risk_band_key"] = [r[0] for r in risk_mapped]
    df["risk_band"] = [r[1] for r in risk_mapped]
    df["date_key"] = df["issue_date_dt"].dt.strftime("%Y%m%d").astype(int)

    return df


def build_star_schema(
    dim_borrower: pd.DataFrame, loans_enriched: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Produce normalized star-schema dimensions and fact table."""
    # dim_loan_product
    dim_product = (
        loans_enriched[["grade", "sub_grade", "purpose", "term_months"]]
        .drop_duplicates()
        .sort_values(["grade", "sub_grade", "purpose", "term_months"])
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))

    # dim_risk_band
    dim_risk_band = pd.DataFrame(
        [
            {
                "risk_band_key": 1,
                "risk_band": "Low Risk",
                "risk_tier_order": 1,
                "score_rule": "Composite Risk Score < 28",
                "recommended_action": "Standard automated approval & prime pricing",
            },
            {
                "risk_band_key": 2,
                "risk_band": "Moderate Risk",
                "risk_tier_order": 2,
                "score_rule": "Composite Risk Score 28-47",
                "recommended_action": "Standard underwriting & routine portfolio tracking",
            },
            {
                "risk_band_key": 3,
                "risk_band": "Elevated Risk",
                "risk_tier_order": 3,
                "score_rule": "Composite Risk Score 48-67",
                "recommended_action": "Income verification & DTI stress-check required",
            },
            {
                "risk_band_key": 4,
                "risk_band": "High Risk",
                "risk_tier_order": 4,
                "score_rule": "Composite Risk Score >= 68",
                "recommended_action": "Senior credit review, lower exposure limit, or decline",
            },
        ]
    )

    # dim_date (full calendar spine covering 2023-01-01 to 2025-12-31)
    cal = pd.date_range("2023-01-01", "2025-12-31", freq="D")
    dim_date = pd.DataFrame(
        {
            "date_key": cal.strftime("%Y%m%d").astype(int),
            "full_date": cal.strftime("%Y-%m-%d"),
            "year": cal.year,
            "quarter": "Q" + cal.quarter.astype(str),
            "month_num": cal.month,
            "month_name": cal.strftime("%b"),
            "year_month": cal.strftime("%Y-%m"),
        }
    )

    # Map product_key back onto loans
    loans_with_prod = loans_enriched.merge(
        dim_product, on=["grade", "sub_grade", "purpose", "term_months"], how="left"
    )
    if loans_with_prod["product_key"].isna().any():
        raise ValueError("Failed to map product_key for some loan rows.")

    fact_loans = loans_with_prod[
        [
            "loan_id",
            "borrower_key",
            "product_key",
            "risk_band_key",
            "date_key",
            "issue_date",
            "loan_amount",
            "interest_rate",
            "dti",
            "installment",
            "total_payment",
            "risk_score",
            "amount_outlier_flag",
            "loan_status",
            "is_default",
        ]
    ].sort_values("loan_id").reset_index(drop=True)

    # Denormalized clean dataset for convenience in Streamlit / quick EDA
    loans_clean = (
        fact_loans.merge(dim_borrower, on="borrower_key", how="left")
        .merge(dim_product, on="product_key", how="left")
        .merge(dim_risk_band[["risk_band_key", "risk_band"]], on="risk_band_key", how="left")
        .merge(dim_date[["date_key", "year", "quarter", "month_num", "year_month"]], on="date_key", how="left")
    )

    return dim_borrower, dim_product, dim_risk_band, dim_date, fact_loans, loans_clean


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_borrowers = pd.read_csv(RAW_DIR / "raw_borrowers.csv")
    raw_loans = pd.read_csv(RAW_DIR / "raw_loans.csv")

    dq_log: list[dict[str, object]] = []
    dim_borrower = clean_borrowers(raw_borrowers, dq_log)
    loans_enriched = clean_loans(raw_loans, dim_borrower, dq_log)

    dim_borrower, dim_product, dim_risk_band, dim_date, fact_loans, loans_clean = build_star_schema(
        dim_borrower, loans_enriched
    )

    dim_borrower.to_csv(CLEAN_DIR / "dim_borrower.csv", index=False)
    dim_product.to_csv(CLEAN_DIR / "dim_loan_product.csv", index=False)
    dim_risk_band.to_csv(CLEAN_DIR / "dim_risk_band.csv", index=False)
    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)
    fact_loans.to_csv(CLEAN_DIR / "fact_loans.csv", index=False)
    loans_clean.to_csv(CLEAN_DIR / "loans_clean.csv", index=False)

    dq_df = pd.DataFrame(dq_log, columns=["issue", "rule_applied", "rows_affected"])
    dq_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    print("Data cleaning complete.")
    print(f"Borrowers: {len(raw_borrowers)} raw -> {len(dim_borrower)} clean")
    print(f"Loans:     {len(raw_loans)} raw -> {len(fact_loans)} clean")
    print(f"Defaults:  {int(fact_loans['is_default'].sum())} ({fact_loans['is_default'].mean()*100:.2f}%)")
    print("\nData Quality Log:")
    print(dq_df.to_string(index=False))


if __name__ == "__main__":
    main()
