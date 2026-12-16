"""
Generate synthetic raw banking loan datasets with realistic data-quality issues.

Outputs:
    data/raw/raw_borrowers.csv
    data/raw/raw_loans.csv

Seed is fixed (SEED = 42) so all downstream KPIs, SQL counts, and tests are
100% reproducible.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd


SEED = 42
N_BORROWERS = 4200
N_LOANS = 5000

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"


REGIONS = {
    "North": ["NY", "PA", "IL", "OH", "MI"],
    "South": ["TX", "FL", "GA", "NC", "VA"],
    "East": ["MA", "NJ", "CT", "MD", "DE"],
    "West": ["CA", "WA", "OR", "AZ", "CO"],
    "Central": ["MO", "KS", "MN", "WI", "IN"],
}

GRADES = ["A", "B", "C", "D", "E", "F", "G"]
GRADE_PROBS = [0.16, 0.27, 0.25, 0.16, 0.09, 0.05, 0.02]
GRADE_BASE_RATE = {
    "A": 6.8,
    "B": 10.2,
    "C": 13.8,
    "D": 17.5,
    "E": 21.0,
    "F": 24.2,
    "G": 27.5,
}
GRADE_BASE_DEFAULT = {
    "A": 0.045,
    "B": 0.095,
    "C": 0.155,
    "D": 0.225,
    "E": 0.305,
    "F": 0.385,
    "G": 0.460,
}

PURPOSES = [
    "debt_consolidation",
    "credit_card",
    "home_improvement",
    "small_business",
    "medical",
    "auto",
    "education",
]
PURPOSE_PROBS = [0.42, 0.20, 0.12, 0.09, 0.06, 0.06, 0.05]
PURPOSE_RISK_ADJ = {
    "debt_consolidation": 0.015,
    "credit_card": -0.015,
    "home_improvement": -0.020,
    "small_business": 0.075,
    "medical": 0.025,
    "auto": -0.030,
    "education": 0.005,
}

HOME_OWNERSHIP = ["RENT", "MORTGAGE", "OWN"]
HOME_PROBS = [0.42, 0.46, 0.12]


def generate_borrowers(rng: np.random.Generator) -> pd.DataFrame:
    """Create clean base borrowers and inject controlled quality issues."""
    borrower_ids = [f"BRW-{i:05d}" for i in range(1, N_BORROWERS + 1)]
    regions = rng.choice(list(REGIONS.keys()), size=N_BORROWERS, p=[0.22, 0.26, 0.16, 0.22, 0.14])
    states = [rng.choice(REGIONS[r]) for r in regions]
    home_own = rng.choice(HOME_OWNERSHIP, size=N_BORROWERS, p=HOME_PROBS)
    emp_years = rng.integers(0, 16, size=N_BORROWERS)

    # Income correlated with home ownership and employment length
    base_income = np.where(
        home_own == "MORTGAGE",
        78000,
        np.where(home_own == "OWN", 68000, 52000),
    )
    incomes = np.round(
        np.clip(
            rng.lognormal(mean=np.log(base_income), sigma=0.45) + emp_years * 1200,
            22000,
            260000,
        ),
        2,
    )

    df = pd.DataFrame(
        {
            "borrower_id": borrower_ids,
            "annual_income": incomes,
            "home_ownership": home_own,
            "emp_length_years": emp_years,
            "region": regions,
            "state_code": states,
        }
    )

    # Inject missing income (210 rows)
    missing_idx = rng.choice(df.index, size=210, replace=False)
    df.loc[missing_idx, "annual_income"] = np.nan

    # Inject invalid negative or zero income (25 rows among non-missing)
    avail = df.index.difference(missing_idx)
    invalid_inc_idx = rng.choice(avail, size=25, replace=False)
    df.loc[invalid_inc_idx[:15], "annual_income"] = -rng.uniform(1500, 25000, size=15).round(2)
    df.loc[invalid_inc_idx[15:], "annual_income"] = 0.0

    # Inject inconsistent text formatting in home_ownership and region
    messy_home_idx = rng.choice(df.index, size=90, replace=False)
    df.loc[messy_home_idx[:35], "home_ownership"] = df.loc[messy_home_idx[:35], "home_ownership"].str.lower()
    df.loc[messy_home_idx[35:70], "home_ownership"] = " " + df.loc[messy_home_idx[35:70], "home_ownership"] + " "
    df.loc[messy_home_idx[70:], "home_ownership"] = "OTHER"

    messy_reg_idx = rng.choice(df.index, size=60, replace=False)
    df.loc[messy_reg_idx[:30], "region"] = df.loc[messy_reg_idx[:30], "region"].str.lower()
    df.loc[messy_reg_idx[30:], "region"] = " " + df.loc[messy_reg_idx[30:], "region"].str.upper() + " "

    # Inject 25 exact duplicate borrower rows
    dup_rows = df.sample(n=25, random_state=SEED)
    df = pd.concat([df, dup_rows], ignore_index=True)
    return df


def generate_loans(rng: np.random.Generator, borrowers_clean_ref: pd.DataFrame) -> pd.DataFrame:
    """Create loan records linked to borrowers and inject quality issues."""
    loan_ids = [f"LN-{100001 + i}" for i in range(N_LOANS)]
    borrower_map = borrowers_clean_ref.set_index("borrower_id")
    sampled_borrowers = rng.choice(borrowers_clean_ref["borrower_id"].values, size=N_LOANS, replace=True)

    grades = rng.choice(GRADES, size=N_LOANS, p=GRADE_PROBS)
    sub_grades = [f"{g}{rng.choice([1, 2])}" for g in grades]
    purposes = rng.choice(PURPOSES, size=N_LOANS, p=PURPOSE_PROBS)
    terms = rng.choice([36, 60], size=N_LOANS, p=[0.72, 0.28])

    # Issue dates across 2023-01-01 to 2025-12-31
    start_ts = pd.Timestamp("2023-01-01").value // 10**9
    end_ts = pd.Timestamp("2025-12-31").value // 10**9
    rand_ts = rng.integers(start_ts, end_ts + 1, size=N_LOANS)
    issue_dates = pd.to_datetime(rand_ts, unit="s").normalize()

    # Realistic loan amount scaled mildly by borrower income
    inc_lookup = borrower_map.loc[sampled_borrowers, "annual_income"].values
    loan_amounts = np.round(
        np.clip(
            rng.normal(loc=14500, scale=7200, size=N_LOANS) + (inc_lookup - 60000) * 0.08,
            1500,
            40000,
        )
        / 100.0
    ) * 100.0

    # Interest rate driven by grade + term + noise
    int_rates = np.round(
        np.array([GRADE_BASE_RATE[g] for g in grades])
        + np.where(terms == 60, 1.4, 0.0)
        + rng.normal(0.0, 0.85, size=N_LOANS),
        2,
    )
    int_rates = np.clip(int_rates, 5.25, 30.99)

    # DTI driven mildly by lower income and higher grade
    dti = np.round(
        np.clip(
            rng.normal(17.5, 7.2, size=N_LOANS)
            + np.where(inc_lookup < 45000, 4.5, np.where(inc_lookup > 110000, -3.5, 0.0)),
            1.5,
            42.0,
        ),
        2,
    )

    # Monthly installment formula
    monthly_rate = (int_rates / 100.0) / 12.0
    installments = np.round(
        loan_amounts * (monthly_rate * (1 + monthly_rate) ** terms) / ((1 + monthly_rate) ** terms - 1),
        2,
    )

    # Default probability driven by grade, purpose, income band, and DTI
    default_probs = np.array([GRADE_BASE_DEFAULT[g] for g in grades])
    default_probs += np.array([PURPOSE_RISK_ADJ[p] for p in purposes])
    default_probs += np.where(inc_lookup < 40000, 0.055, np.where(inc_lookup >= 120000, -0.045, 0.0))
    default_probs += np.where(dti > 25.0, 0.045, 0.0)
    default_probs = np.clip(default_probs, 0.02, 0.65)

    # Determine status: newer loans (2025 H2) have more Current/Late; older loans mostly settled
    statuses = []
    total_payments = []
    for i in range(N_LOANS):
        dt = issue_dates[i]
        is_recent = dt >= pd.Timestamp("2025-07-01")
        if is_recent and rng.random() < 0.58:
            st = "Late" if rng.random() < 0.14 else "Current"
        else:
            st = "Charged Off" if rng.random() < default_probs[i] else "Fully Paid"
        statuses.append(st)

        if st == "Fully Paid":
            tot = np.round(installments[i] * terms[i] * rng.uniform(0.88, 1.02), 2)
        elif st == "Charged Off":
            tot = np.round(loan_amounts[i] * rng.uniform(0.18, 0.55), 2)
        elif st == "Current":
            tot = np.round(loan_amounts[i] * rng.uniform(0.15, 0.60), 2)
        else:
            tot = np.round(loan_amounts[i] * rng.uniform(0.12, 0.45), 2)
        total_payments.append(tot)

    df = pd.DataFrame(
        {
            "loan_id": loan_ids,
            "borrower_id": sampled_borrowers,
            "issue_date": issue_dates.strftime("%Y-%m-%d"),
            "grade": grades,
            "sub_grade": sub_grades,
            "purpose": purposes,
            "term_months": terms,
            "loan_amount": loan_amounts,
            "interest_rate": int_rates,
            "dti": dti,
            "installment": installments,
            "total_payment": total_payments,
            "loan_status": statuses,
        }
    )

    # --- Inject Realistic Data-Quality Issues ---
    # 1. Extreme / invalid loan amounts (35 rows: negative, zero, extreme > 50k)
    extreme_idx = rng.choice(df.index, size=35, replace=False)
    df.loc[extreme_idx[:8], "loan_amount"] = -rng.uniform(2000, 18000, size=8).round(0)
    df.loc[extreme_idx[8:13], "loan_amount"] = 0.0
    df.loc[extreme_idx[13:], "loan_amount"] = rng.choice(
        [185000.0, 450000.0, 999999.0, 2500000.0, 9999999.0], size=22
    )

    # 2. Inconsistent status codes (420 rows)
    status_mess_idx = rng.choice(df.index, size=420, replace=False)
    status_variants = {
        "Charged Off": ["default", "DEFAULT", "charged_off", "CO", " Chg Off "],
        "Fully Paid": ["fully paid", "PAID", "FP", "Paid ", "FullyPaid"],
        "Current": ["current", "CURR", " Current ", "Active"],
        "Late": ["LATE", "late", "30+ DPD", "Late (31-120 days)"],
    }
    for idx in status_mess_idx:
        canonical = df.at[idx, "loan_status"]
        df.at[idx, "loan_status"] = rng.choice(status_variants[canonical])

    # 3. Inconsistent grade and purpose text formatting (140 rows)
    grade_mess_idx = rng.choice(df.index, size=80, replace=False)
    df.loc[grade_mess_idx[:40], "grade"] = df.loc[grade_mess_idx[:40], "grade"].str.lower()
    df.loc[grade_mess_idx[40:], "grade"] = " " + df.loc[grade_mess_idx[40:], "grade"] + " "

    purpose_mess_idx = rng.choice(df.index, size=110, replace=False)
    df.loc[purpose_mess_idx[:55], "purpose"] = (
        df.loc[purpose_mess_idx[:55], "purpose"].str.replace("_", " ").str.title()
    )
    df.loc[purpose_mess_idx[55:], "purpose"] = " " + df.loc[purpose_mess_idx[55:], "purpose"] + " "

    # 4. Invalid interest rates (20 rows) & out-of-range DTI (20 rows)
    rate_idx = rng.choice(df.index, size=20, replace=False)
    df.loc[rate_idx[:10], "interest_rate"] = np.nan
    df.loc[rate_idx[10:15], "interest_rate"] = -1.5
    df.loc[rate_idx[15:], "interest_rate"] = 142.0

    dti_idx = rng.choice(df.index, size=20, replace=False)
    df.loc[dti_idx[:10], "dti"] = -4.2
    df.loc[dti_idx[10:], "dti"] = 88.5

    # 5. Mixed date formats (90 rows)
    date_mess_idx = rng.choice(df.index, size=90, replace=False)
    parsed_dates = pd.to_datetime(df.loc[date_mess_idx, "issue_date"])
    df.loc[date_mess_idx[:45], "issue_date"] = parsed_dates.iloc[:45].dt.strftime("%Y/%m/%d")
    df.loc[date_mess_idx[45:], "issue_date"] = parsed_dates.iloc[45:].dt.strftime("%d-%m-%Y")

    # 6. Inject 45 exact duplicate loan rows
    dup_loans = df.sample(n=45, random_state=SEED)
    df = pd.concat([df, dup_loans], ignore_index=True)
    return df


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    raw_borrowers = generate_borrowers(rng)
    # Build clean income reference before missing/invalid injection is only needed for realistic loan generation;
    # reload clean slice by replacing invalid incomes temporarily for realistic loan sizing.
    ref_borrowers = raw_borrowers.drop_duplicates(subset=["borrower_id"]).copy()
    valid_mask = ref_borrowers["annual_income"].notna() & (ref_borrowers["annual_income"] > 0)
    median_inc = ref_borrowers.loc[valid_mask, "annual_income"].median()
    ref_borrowers.loc[~valid_mask, "annual_income"] = median_inc

    raw_loans = generate_loans(rng, ref_borrowers)

    borrowers_path = RAW_DIR / "raw_borrowers.csv"
    loans_path = RAW_DIR / "raw_loans.csv"
    raw_borrowers.to_csv(borrowers_path, index=False)
    raw_loans.to_csv(loans_path, index=False)

    print(f"Generated {len(raw_borrowers)} raw borrower rows -> {borrowers_path}")
    print(f"Generated {len(raw_loans)} raw loan rows -> {loans_path}")


if __name__ == "__main__":
    main()
