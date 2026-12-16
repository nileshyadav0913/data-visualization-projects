"""
Streamlit Loan Default Analysis & Risk Dashboard.

Reads cleaned star-schema data from data/clean/fact_loans.csv (and dimension tables),
provides sidebar filters, displays 4 KPI tiles and 3 interactive charts, and includes
a data source caption.

Run with:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st


BASE_DIR = Path(__file__).resolve().parents[1]
CLEAN_DIR = BASE_DIR / "data" / "clean"


st.set_page_config(
    page_title="Loan Default Analysis & Risk Dashboard",
    page_icon="🏦",
    layout="wide",
)


@st.cache_data
def load_star_schema() -> pd.DataFrame:
    """Load fact_loans.csv and join star-schema dimension attributes."""
    fact = pd.read_csv(CLEAN_DIR / "fact_loans.csv")
    dim_b = pd.read_csv(CLEAN_DIR / "dim_borrower.csv")
    dim_p = pd.read_csv(CLEAN_DIR / "dim_loan_product.csv")
    dim_r = pd.read_csv(CLEAN_DIR / "dim_risk_band.csv")
    dim_d = pd.read_csv(CLEAN_DIR / "dim_date.csv")

    return (
        fact.merge(dim_b, on="borrower_key", how="left")
        .merge(dim_p, on="product_key", how="left")
        .merge(dim_r, on="risk_band_key", how="left")
        .merge(dim_d, on="date_key", how="left")
    )


def main() -> None:
    st.title("🏦 Loan Default Analysis & Risk Dashboard")
    st.caption(
        "Data Source: Cleaned Banking Loan Star Schema (data/clean/fact_loans.csv + dimensions; "
        "reproducible synthetic banking dataset, seed=42, reconciled with SQLite & Oracle SQL)."
    )

    df = load_star_schema()

    # Sidebar Filters
    st.sidebar.header("Portfolio Filters")
    years = sorted(df["year"].unique().tolist())
    sel_years = st.sidebar.multiselect("Origination Year", years, default=years)

    regions = sorted(df["region"].unique().tolist())
    sel_regions = st.sidebar.multiselect("Region", regions, default=regions)

    grades = sorted(df["grade"].unique().tolist())
    sel_grades = st.sidebar.multiselect("Credit Grade", grades, default=grades)

    income_order = [
        "Low (<40k)",
        "Lower-Middle (40k-75k)",
        "Upper-Middle (75k-120k)",
        "High (>=120k)",
    ]
    sel_income = st.sidebar.multiselect("Income Band", income_order, default=income_order)

    purposes = sorted(df["purpose"].unique().tolist())
    sel_purposes = st.sidebar.multiselect("Loan Purpose", purposes, default=purposes)

    risk_order = ["Low Risk", "Moderate Risk", "Elevated Risk", "High Risk"]
    sel_risks = st.sidebar.multiselect("Risk Band", risk_order, default=risk_order)

    filtered = df[
        df["year"].isin(sel_years)
        & df["region"].isin(sel_regions)
        & df["grade"].isin(sel_grades)
        & df["income_band"].isin(sel_income)
        & df["purpose"].isin(sel_purposes)
        & df["risk_band"].isin(sel_risks)
    ]

    if filtered.empty:
        st.warning("No loans match the selected filters. Adjust sidebar selections.")
        return

    # 4 KPI Tiles
    total_loans = len(filtered)
    total_defaults = int(filtered["is_default"].sum())
    default_rate = 100.0 * total_defaults / total_loans
    total_funded = filtered["loan_amount"].sum()
    defaulted_principal = filtered.loc[filtered["is_default"] == 1, "loan_amount"].sum()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Loans", f"{total_loans:,}", f"{total_defaults:,} Defaults")
    col2.metric("Overall Default Rate", f"{default_rate:.2f}%")
    col3.metric("Total Funded Principal", f"${total_funded:,.0f}")
    col4.metric("Defaulted Principal", f"${defaulted_principal:,.0f}")

    st.divider()

    # Chart 1 & Chart 2
    c_left, c_right = st.columns(2)

    with c_left:
        grade_df = (
            filtered.groupby("grade", as_index=False)
            .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"))
            .sort_values("grade")
        )
        grade_df["default_rate_pct"] = (100.0 * grade_df["defaults"] / grade_df["loans"]).round(2)
        fig_grade = px.bar(
            grade_df,
            x="grade",
            y="default_rate_pct",
            text="default_rate_pct",
            color="default_rate_pct",
            color_continuous_scale="Reds",
            title="Default Rate (%) by Credit Grade",
            labels={"grade": "Credit Grade", "default_rate_pct": "Default Rate (%)"},
        )
        fig_grade.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig_grade.update_layout(coloraxis_showscale=False)
        st.plotly_chart(fig_grade, use_container_width=True)

    with c_right:
        rb_df = (
            filtered.groupby(["risk_tier_order", "risk_band"], as_index=False)
            .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"))
            .sort_values("risk_tier_order")
        )
        rb_df["default_rate_pct"] = (100.0 * rb_df["defaults"] / rb_df["loans"]).round(2)
        fig_rb = px.bar(
            rb_df,
            x="risk_band",
            y="default_rate_pct",
            text="default_rate_pct",
            color="risk_band",
            color_discrete_map={
                "Low Risk": "#16A34A",
                "Moderate Risk": "#EAB308",
                "Elevated Risk": "#F97316",
                "High Risk": "#B91C1C",
            },
            title="Default Rate (%) by Composite Risk Band",
            labels={"risk_band": "Risk Band", "default_rate_pct": "Default Rate (%)"},
        )
        fig_rb.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig_rb.update_layout(showlegend=False)
        st.plotly_chart(fig_rb, use_container_width=True)

    # Chart 3: Monthly Default Rate Trend
    monthly_df = (
        filtered.groupby("year_month", as_index=False)
        .agg(loans=("loan_id", "count"), defaults=("is_default", "sum"))
        .sort_values("year_month")
    )
    monthly_df["default_rate_pct"] = (100.0 * monthly_df["defaults"] / monthly_df["loans"]).round(2)
    fig_trend = px.line(
        monthly_df,
        x="year_month",
        y="default_rate_pct",
        markers=True,
        title="Monthly Default Rate (%) Trend",
        labels={"year_month": "Origination Month", "default_rate_pct": "Default Rate (%)"},
    )
    fig_trend.update_traces(line_color="#B91C1C")
    st.plotly_chart(fig_trend, use_container_width=True)


if __name__ == "__main__":
    main()
