"""
Compute portfolio KPIs on cleaned star-schema data, save reports/kpis.json,
and generate 4 analytical PNG charts with clear titles and axis labels.

Assumptions (documented inline per project requirements):
1. A loan is classified as defaulted (is_default = 1) strictly when loan_status == 'Charged Off'.
   'Late' loans are monitored separately and excluded from realized defaults until charged off.
2. Overall Default Rate = total_defaults / total_loans across all 5,000 originated loans.
   Completed-Loan Default Rate = total_defaults / (Fully Paid + Charged Off loans).
3. Extreme loan_amount values (> $50,000) were capped at the $40,000 policy ceiling during
   cleaning, so funded exposure reflects policy-capped principal.
4. Missing/non-positive annual_income values were imputed using (region, home_ownership) medians
   so no borrower records were silently dropped.
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


BASE_DIR = Path(__file__).resolve().parents[1]
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
FIG_DIR = REPORTS_DIR / "figures"

INCOME_ORDER = [
    "Low (<40k)",
    "Lower-Middle (40k-75k)",
    "Upper-Middle (75k-120k)",
    "High (>=120k)",
]
RISK_ORDER = ["Low Risk", "Moderate Risk", "Elevated Risk", "High Risk"]


def load_joined_data() -> pd.DataFrame:
    """Load star-schema CSVs and join dimensions onto fact_loans."""
    fact = pd.read_csv(CLEAN_DIR / "fact_loans.csv")
    dim_b = pd.read_csv(CLEAN_DIR / "dim_borrower.csv")
    dim_p = pd.read_csv(CLEAN_DIR / "dim_loan_product.csv")
    dim_r = pd.read_csv(CLEAN_DIR / "dim_risk_band.csv")
    dim_d = pd.read_csv(CLEAN_DIR / "dim_date.csv")

    df = (
        fact.merge(dim_b, on="borrower_key", how="left")
        .merge(dim_p, on="product_key", how="left")
        .merge(dim_r, on="risk_band_key", how="left")
        .merge(dim_d, on="date_key", how="left")
    )
    return df


def compute_kpis(df: pd.DataFrame) -> dict:
    """Calculate core banking KPIs and segment breakdowns."""
    total_loans = int(len(df))
    total_defaults = int(df["is_default"].sum())
    completed_mask = df["loan_status"].isin(["Fully Paid", "Charged Off"])
    completed_loans = int(completed_mask.sum())
    total_funded = round(float(df["loan_amount"].sum()), 2)
    defaulted_principal = round(float(df.loc[df["is_default"] == 1, "loan_amount"].sum()), 2)
    total_collected = round(float(df["total_payment"].sum()), 2)

    by_grade = (
        df.groupby("grade", as_index=False)
        .agg(
            loan_count=("loan_id", "count"),
            default_count=("is_default", "sum"),
            avg_interest_rate_pct=("interest_rate", "mean"),
            total_funded_amount=("loan_amount", "sum"),
        )
        .sort_values("grade")
    )
    by_grade["default_rate_pct"] = (100.0 * by_grade["default_count"] / by_grade["loan_count"]).round(2)
    by_grade["avg_interest_rate_pct"] = by_grade["avg_interest_rate_pct"].round(2)
    by_grade["total_funded_amount"] = by_grade["total_funded_amount"].round(2)

    by_income = (
        df.groupby("income_band", as_index=False)
        .agg(
            loan_count=("loan_id", "count"),
            default_count=("is_default", "sum"),
            avg_dti_pct=("dti", "mean"),
            defaulted_principal=("loan_amount", lambda s: s[df.loc[s.index, "is_default"] == 1].sum()),
        )
    )
    by_income["default_rate_pct"] = (100.0 * by_income["default_count"] / by_income["loan_count"]).round(2)
    by_income["avg_dti_pct"] = by_income["avg_dti_pct"].round(2)
    by_income["defaulted_principal"] = by_income["defaulted_principal"].round(2)
    by_income["income_band"] = pd.Categorical(by_income["income_band"], categories=INCOME_ORDER, ordered=True)
    by_income = by_income.sort_values("income_band")

    by_purpose = (
        df.groupby("purpose", as_index=False)
        .agg(
            loan_count=("loan_id", "count"),
            default_count=("is_default", "sum"),
            total_funded_amount=("loan_amount", "sum"),
            defaulted_principal=("loan_amount", lambda s: s[df.loc[s.index, "is_default"] == 1].sum()),
        )
    )
    by_purpose["default_rate_pct"] = (100.0 * by_purpose["default_count"] / by_purpose["loan_count"]).round(2)
    by_purpose["total_funded_amount"] = by_purpose["total_funded_amount"].round(2)
    by_purpose["defaulted_principal"] = by_purpose["defaulted_principal"].round(2)
    by_purpose = by_purpose.sort_values(["default_rate_pct", "loan_count"], ascending=[False, False])

    by_risk_band = (
        df.groupby(["risk_tier_order", "risk_band"], as_index=False)
        .agg(
            loan_count=("loan_id", "count"),
            default_count=("is_default", "sum"),
            total_funded_amount=("loan_amount", "sum"),
            avg_risk_score=("risk_score", "mean"),
        )
        .sort_values("risk_tier_order")
    )
    by_risk_band["portfolio_share_pct"] = (100.0 * by_risk_band["loan_count"] / total_loans).round(2)
    by_risk_band["default_share_pct"] = (100.0 * by_risk_band["default_count"] / total_defaults).round(2)
    by_risk_band["default_rate_pct"] = (100.0 * by_risk_band["default_count"] / by_risk_band["loan_count"]).round(2)
    by_risk_band["avg_risk_score"] = by_risk_band["avg_risk_score"].round(2)
    by_risk_band["total_funded_amount"] = by_risk_band["total_funded_amount"].round(2)

    by_region = (
        df.groupby("region", as_index=False)
        .agg(
            loan_count=("loan_id", "count"),
            default_count=("is_default", "sum"),
            total_funded_amount=("loan_amount", "sum"),
        )
    )
    by_region["default_rate_pct"] = (100.0 * by_region["default_count"] / by_region["loan_count"]).round(2)
    by_region["total_funded_amount"] = by_region["total_funded_amount"].round(2)
    by_region = by_region.sort_values("default_rate_pct", ascending=False)

    kpis = {
        "portfolio_summary": {
            "total_loans": total_loans,
            "total_defaults": total_defaults,
            "overall_default_rate_pct": round(100.0 * total_defaults / total_loans, 2),
            "completed_loans": completed_loans,
            "completed_default_rate_pct": round(100.0 * total_defaults / completed_loans, 2),
            "total_funded_amount": total_funded,
            "defaulted_principal": defaulted_principal,
            "principal_loss_rate_pct": round(100.0 * defaulted_principal / total_funded, 2),
            "total_payment_collected": total_collected,
            "avg_loan_amount": round(float(df["loan_amount"].mean()), 2),
            "avg_interest_rate_pct": round(float(df["interest_rate"].mean()), 2),
            "avg_dti_pct": round(float(df["dti"].mean()), 2),
        },
        "by_grade": by_grade.to_dict(orient="records"),
        "by_income_band": by_income.assign(income_band=by_income["income_band"].astype(str)).to_dict(orient="records"),
        "by_purpose": by_purpose.to_dict(orient="records"),
        "by_risk_band": by_risk_band.to_dict(orient="records"),
        "by_region": by_region.to_dict(orient="records"),
    }
    return kpis


def generate_charts(df: pd.DataFrame) -> None:
    """Create 4 PNG charts covering trend, region, category, and risk-band problem area."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")

    # 1. Monthly Trend: Originations & Default Rate
    monthly = (
        df.groupby("year_month", as_index=False)
        .agg(loan_count=("loan_id", "count"), defaults=("is_default", "sum"))
        .sort_values("year_month")
    )
    monthly["default_rate_pct"] = 100.0 * monthly["defaults"] / monthly["loan_count"]

    fig, ax1 = plt.subplots(figsize=(12, 5))
    ax1.bar(monthly["year_month"], monthly["loan_count"], color="#CBD5E1", label="Originated Loans")
    ax1.set_ylabel("Originated Loans (Count)", color="#334155")
    ax1.set_xlabel("Origination Month (YYYY-MM)")
    ax1.tick_params(axis="x", rotation=60)

    ax2 = ax1.twinx()
    ax2.plot(
        monthly["year_month"],
        monthly["default_rate_pct"],
        color="#B91C1C",
        marker="o",
        linewidth=2.2,
        label="Default Rate (%)",
    )
    ax2.set_ylabel("Default Rate (%)", color="#B91C1C")
    ax2.set_ylim(0, max(monthly["default_rate_pct"].max() * 1.25, 25))
    ax1.set_title("Monthly Loan Originations & Default Rate Trend (2023-2025)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "01_monthly_default_trend.png", dpi=150)
    plt.close(fig)

    # 2. By Region & Income Band (Heatmap + Regional Bar)
    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(13, 5))
    reg_df = (
        df.groupby("region", as_index=False)
        .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"))
    )
    reg_df["default_rate_pct"] = 100.0 * reg_df["defaults"] / reg_df["loans"]
    reg_df = reg_df.sort_values("default_rate_pct", ascending=False)

    sns.barplot(data=reg_df, x="region", y="default_rate_pct", hue="region", palette="Blues_d", legend=False, ax=ax_l)
    ax_l.set_title("Default Rate (%) by Geographic Region", fontsize=12, fontweight="bold")
    ax_l.set_xlabel("Region")
    ax_l.set_ylabel("Default Rate (%)")
    for p in ax_l.patches:
        ax_l.annotate(f"{p.get_height():.1f}%", (p.get_x() + p.get_width() / 2, p.get_height()), ha="center", va="bottom", fontsize=9)

    piv = df.pivot_table(index="region", columns="income_band", values="is_default", aggfunc="mean") * 100.0
    piv = piv[INCOME_ORDER]
    sns.heatmap(piv, annot=True, fmt=".1f", cmap="YlOrRd", ax=ax_r, cbar_kws={"label": "Default Rate (%)"})
    ax_r.set_title("Default Rate (%) Matrix: Region x Income Band", fontsize=12, fontweight="bold")
    ax_r.set_xlabel("Borrower Income Band")
    ax_r.set_ylabel("Region")
    ax_r.tick_params(axis="x", rotation=20)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "02_default_rate_by_region.png", dpi=150)
    plt.close(fig)

    # 3. By Category: Credit Grade (A-G) & Loan Purpose
    fig, (ax_g, ax_p) = plt.subplots(1, 2, figsize=(13, 5))
    grade_df = (
        df.groupby("grade", as_index=False)
        .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"))
        .sort_values("grade")
    )
    grade_df["default_rate_pct"] = 100.0 * grade_df["defaults"] / grade_df["loans"]
    sns.barplot(data=grade_df, x="grade", y="default_rate_pct", hue="grade", palette="Reds", legend=False, ax=ax_g)
    ax_g.set_title("Default Rate (%) by Credit Grade (A-G)", fontsize=12, fontweight="bold")
    ax_g.set_xlabel("Credit Grade")
    ax_g.set_ylabel("Default Rate (%)")
    for p in ax_g.patches:
        ax_g.annotate(f"{p.get_height():.1f}%", (p.get_x() + p.get_width() / 2, p.get_height()), ha="center", va="bottom", fontsize=9)

    purp_df = (
        df.groupby("purpose", as_index=False)
        .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"))
    )
    purp_df["default_rate_pct"] = 100.0 * purp_df["defaults"] / purp_df["loans"]
    purp_df = purp_df.sort_values("default_rate_pct", ascending=True)
    ax_p.barh(purp_df["purpose"], purp_df["default_rate_pct"], color="#1D4ED8")
    ax_p.set_title("Default Rate (%) by Loan Purpose", fontsize=12, fontweight="bold")
    ax_p.set_xlabel("Default Rate (%)")
    ax_p.set_ylabel("Loan Purpose")
    for i, v in enumerate(purp_df["default_rate_pct"]):
        ax_p.text(v + 0.3, i, f"{v:.1f}%", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "03_default_rate_by_category.png", dpi=150)
    plt.close(fig)

    # 4. Problem Area: Risk Band Concentration (Share of Loans vs Share of Defaults)
    rb_df = (
        df.groupby(["risk_tier_order", "risk_band"], as_index=False)
        .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"))
        .sort_values("risk_tier_order")
    )
    rb_df["loan_share_pct"] = 100.0 * rb_df["loans"] / rb_df["loans"].sum()
    rb_df["default_share_pct"] = 100.0 * rb_df["defaults"] / rb_df["defaults"].sum()
    rb_df["default_rate_pct"] = 100.0 * rb_df["defaults"] / rb_df["loans"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    x = range(len(rb_df))
    w = 0.36
    ax1.bar([i - w / 2 for i in x], rb_df["loan_share_pct"], width=w, label="Portfolio Loan Share (%)", color="#64748B")
    ax1.bar([i + w / 2 for i in x], rb_df["default_share_pct"], width=w, label="Share of All Defaults (%)", color="#DC2626")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(rb_df["risk_band"], rotation=15)
    ax1.set_ylabel("Percentage Share (%)")
    ax1.set_xlabel("Composite Risk Band")
    ax1.set_title("Risk Concentration: Loan Volume vs Default Share", fontsize=12, fontweight="bold")
    ax1.legend()

    sns.barplot(data=rb_df, x="risk_band", y="default_rate_pct", hue="risk_band", palette=["#16A34A", "#EAB308", "#F97316", "#B91C1C"], legend=False, ax=ax2)
    ax2.set_title("Observed Default Rate (%) by Risk Band", fontsize=12, fontweight="bold")
    ax2.set_xlabel("Composite Risk Band")
    ax2.set_ylabel("Default Rate (%)")
    ax2.tick_params(axis="x", rotation=15)
    for p in ax2.patches:
        ax2.annotate(f"{p.get_height():.1f}%", (p.get_x() + p.get_width() / 2, p.get_height()), ha="center", va="bottom", fontsize=9)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "04_risk_band_problem_area.png", dpi=150)
    plt.close(fig)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df = load_joined_data()
    kpis = compute_kpis(df)

    kpis_path = REPORTS_DIR / "kpis.json"
    kpis_path.write_text(json.dumps(kpis, indent=2), encoding="utf-8")
    generate_charts(df)

    print(f"Saved KPIs -> {kpis_path}")
    print(f"Portfolio Summary: {json.dumps(kpis['portfolio_summary'], indent=2)}")
    print(f"Saved 4 PNG charts -> {FIG_DIR}")


if __name__ == "__main__":
    main()
