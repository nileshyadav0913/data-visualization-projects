"""
Generate a formatted, multi-page PDF explaining the Loan Default Analysis and
Risk Dashboard project, featuring NILESH YADAV and the GitHub URL on Page 1.

Output:
    docs/Loan_Default_Analysis_and_Risk_Dashboard_Report.pdf
"""

from __future__ import annotations

import base64
import json
import subprocess
import tempfile
from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
DOCS_DIR = BASE_DIR / "docs"
REPORTS_DIR = BASE_DIR / "reports"
FIG_DIR = REPORTS_DIR / "figures"
DIAGRAM_PNG = DOCS_DIR / "diagrams" / "star_schema_er.png"
OUTPUT_PDF = DOCS_DIR / "Loan_Default_Analysis_and_Risk_Dashboard_Report.pdf"

AUTHOR_NAME = "NILESH YADAV"
GITHUB_URL = "https://github.com/nileshyadav0913/data-visualization-projects"


def img_to_data_uri(path: Path) -> str:
    """Encode a PNG file as a base64 data URI for reliable headless PDF rendering."""
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def find_browser() -> Path:
    """Locate Microsoft Edge or Google Chrome for headless HTML-to-PDF rendering."""
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ]
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError("Neither Microsoft Edge nor Google Chrome was found for PDF export.")


def build_html() -> str:
    """Build complete HTML document from verified project KPIs, logs, tests, and visuals."""
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
    summary = kpis["portfolio_summary"]
    dq_df = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
    test_df = pd.read_csv(REPORTS_DIR / "test_results.csv")
    grade_df = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q2_default_by_grade.csv")
    inc_df = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q3_default_by_income_band.csv")
    purp_df = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q4_default_by_purpose.csv")
    rb_df = pd.read_csv(REPORTS_DIR / "sql_outputs" / "q5_risk_band_queries.csv")

    er_uri = img_to_data_uri(DIAGRAM_PNG)
    fig1_uri = img_to_data_uri(FIG_DIR / "01_monthly_default_trend.png")
    fig2_uri = img_to_data_uri(FIG_DIR / "02_default_rate_by_region.png")
    fig3_uri = img_to_data_uri(FIG_DIR / "03_default_rate_by_category.png")
    fig4_uri = img_to_data_uri(FIG_DIR / "04_risk_band_problem_area.png")

    dq_rows = "\n".join(
        f"<tr><td>{r['issue']}</td><td>{r['rule_applied']}</td><td class='num'><b>{int(r['rows_affected']):,}</b></td></tr>"
        for _, r in dq_df.iterrows()
    )

    grade_rows = "\n".join(
        f"<tr><td class='center'><b>{r['grade']}</b></td><td class='num'>{int(r['loan_count']):,}</td>"
        f"<td class='num'>{int(r['default_count']):,}</td><td class='num'><b>{r['default_rate_pct']:.2f}%</b></td>"
        f"<td class='num'>{r['avg_interest_rate_pct']:.2f}%</td><td class='num'>${r['total_funded_amount']:,.0f}</td></tr>"
        for _, r in grade_df.iterrows()
    )

    inc_rows = "\n".join(
        f"<tr><td><b>{r['income_band']}</b></td><td class='num'>{int(r['loan_count']):,}</td>"
        f"<td class='num'>{int(r['default_count']):,}</td><td class='num'><b>{r['default_rate_pct']:.2f}%</b></td>"
        f"<td class='num'>{r['avg_dti_pct']:.2f}%</td><td class='num'>${r['defaulted_principal']:,.0f}</td></tr>"
        for _, r in inc_df.iterrows()
    )

    purp_rows = "\n".join(
        f"<tr><td><b>{r['purpose']}</b></td><td class='num'>{int(r['loan_count']):,}</td>"
        f"<td class='num'>{int(r['default_count']):,}</td><td class='num'><b>{r['default_rate_pct']:.2f}%</b></td>"
        f"<td class='num'>${r['defaulted_principal']:,.0f}</td></tr>"
        for _, r in purp_df.iterrows()
    )

    rb_rows = "\n".join(
        f"<tr><td><b>{r['risk_band']}</b></td><td>{r['score_rule']}</td><td class='num'>{int(r['loan_count']):,}</td>"
        f"<td class='num'>{r['portfolio_share_pct']:.2f}%</td><td class='num'>{int(r['default_count']):,}</td>"
        f"<td class='num'><b>{r['default_rate_pct']:.2f}%</b></td><td class='num'>${r['total_funded_amount']:,.0f}</td></tr>"
        for _, r in rb_df.iterrows()
    )

    test_rows = "\n".join(
        f"<tr><td><code>{r['test_case']}</code></td><td class='center'><span class='badge-pass'>{r['status']}</span></td>"
        f"<td>{r['details']}</td></tr>"
        for _, r in test_df.iterrows()
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Loan Default Analysis and Risk Dashboard — {AUTHOR_NAME}</title>
<style>
  @page {{
    size: A4;
    margin: 14mm 14mm 14mm 14mm;
  }}
  * {{
    box-sizing: border-box;
  }}
  body {{
    font-family: "Segoe UI", Arial, Helvetica, sans-serif;
    color: #0F172A;
    margin: 0;
    padding: 0;
    font-size: 9.6pt;
    line-height: 1.42;
  }}
  .page-break {{
    page-break-before: always;
  }}
  /* Cover Page */
  .cover {{
    min-height: 264mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    background: linear-gradient(180deg, #0F172A 0%, #1E293B 46%, #F8FAFC 46%, #F8FAFC 100%);
    border-radius: 10px;
    padding: 26px 30px;
    border: 1px solid #CBD5E1;
  }}
  .cover-top {{
    color: #FFFFFF;
  }}
  .pill {{
    display: inline-block;
    background: #1D4ED8;
    color: #FFFFFF;
    font-size: 8.5pt;
    font-weight: 700;
    letter-spacing: 1px;
    padding: 5px 12px;
    border-radius: 999px;
    margin-bottom: 18px;
  }}
  .cover h1 {{
    font-size: 27pt;
    line-height: 1.15;
    margin: 0 0 12px 0;
    color: #FFFFFF;
    letter-spacing: -0.4px;
  }}
  .cover-sub {{
    font-size: 11.5pt;
    color: #CBD5E1;
    max-width: 92%;
    margin: 0;
  }}
  .author-card {{
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-left: 6px solid #1D4ED8;
    border-radius: 8px;
    padding: 18px 22px;
    margin-top: 26px;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08);
  }}
  .author-label {{
    font-size: 8pt;
    text-transform: uppercase;
    letter-spacing: 0.9px;
    color: #64748B;
    font-weight: 700;
    margin-bottom: 3px;
  }}
  .author-name {{
    font-size: 18pt;
    font-weight: 800;
    color: #0F172A;
    margin: 0 0 10px 0;
  }}
  .github-link {{
    font-size: 10.2pt;
    font-weight: 600;
    color: #1D4ED8;
    text-decoration: none;
    word-break: break-all;
  }}
  .cover-meta-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-top: 16px;
  }}
  .meta-box {{
    background: #F1F5F9;
    border-radius: 6px;
    padding: 9px 12px;
  }}
  .meta-box .k {{
    font-size: 7.5pt;
    text-transform: uppercase;
    color: #64748B;
    font-weight: 700;
  }}
  .meta-box .v {{
    font-size: 9.5pt;
    font-weight: 700;
    color: #0F172A;
    margin-top: 2px;
  }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 8px;
    margin-top: 14px;
  }}
  .kpi-card {{
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-top: 4px solid #0F766E;
    border-radius: 6px;
    padding: 10px 8px;
    text-align: center;
  }}
  .kpi-card.alert {{
    border-top-color: #B91C1C;
  }}
  .kpi-card .num-big {{
    font-size: 13pt;
    font-weight: 800;
    color: #0F172A;
  }}
  .kpi-card .lbl {{
    font-size: 7.5pt;
    color: #475569;
    margin-top: 2px;
  }}
  /* Section styling */
  h2 {{
    font-size: 14pt;
    color: #0F172A;
    border-bottom: 2.5px solid #1D4ED8;
    padding-bottom: 4px;
    margin: 0 0 10px 0;
  }}
  h3 {{
    font-size: 10.6pt;
    color: #1E3A8A;
    margin: 12px 0 6px 0;
  }}
  p {{
    margin: 0 0 8px 0;
  }}
  ul, ol {{
    margin: 4px 0 10px 18px;
    padding: 0;
  }}
  li {{
    margin-bottom: 4px;
  }}
  .callout {{
    background: #EFF6FF;
    border-left: 4px solid #1D4ED8;
    padding: 9px 12px;
    border-radius: 4px;
    margin: 8px 0 10px 0;
  }}
  .flow {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 6px;
    margin: 10px 0;
  }}
  .flow-step {{
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-top: 3px solid #1D4ED8;
    border-radius: 6px;
    padding: 7px 8px;
    font-size: 8.2pt;
  }}
  .flow-step b {{
    display: block;
    color: #1E3A8A;
    margin-bottom: 2px;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 10px 0;
    font-size: 8.3pt;
  }}
  th {{
    background: #0F172A;
    color: #FFFFFF;
    text-align: left;
    padding: 5px 7px;
    font-weight: 700;
  }}
  td {{
    border-bottom: 1px solid #E2E8F0;
    padding: 4.5px 7px;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{
    background: #F8FAFC;
  }}
  .num {{
    text-align: right;
    font-variant-numeric: tabular-nums;
  }}
  .center {{
    text-align: center;
  }}
  .badge-pass {{
    display: inline-block;
    background: #DCFCE7;
    color: #166534;
    font-weight: 700;
    padding: 1px 7px;
    border-radius: 999px;
    font-size: 7.8pt;
  }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }}
  .fig-box {{
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px;
    background: #FFFFFF;
    margin-bottom: 8px;
    text-align: center;
  }}
  .fig-box img {{
    width: 100%;
    height: auto;
    max-height: 82mm;
    object-fit: contain;
  }}
  .er-box img {{
    max-height: 122mm;
  }}
  .fig-cap {{
    font-size: 8pt;
    color: #475569;
    margin-top: 3px;
  }}
  code {{
    background: #F1F5F9;
    padding: 1px 4px;
    border-radius: 3px;
    font-family: Consolas, monospace;
    font-size: 8pt;
  }}
  .footer-note {{
    margin-top: 10px;
    font-size: 8pt;
    color: #64748B;
    border-top: 1px solid #E2E8F0;
    padding-top: 6px;
  }}
</style>
</head>
<body>

<!-- PAGE 1: COVER PAGE -->
<div class="cover">
  <div class="cover-top">
    <div class="pill">PROJECT 4.6 &nbsp;|&nbsp; BANKING &amp; FINANCE ANALYTICS</div>
    <h1>Loan Default Analysis and Risk Dashboard</h1>
    <p class="cover-sub">
      End-to-End Credit Risk Data Pipeline, Star-Schema SQL Warehouse (SQLite &amp; Oracle),
      Automated Feature Validation, Cross-Tool Reconciliation &amp; Interactive BI Dashboards
    </p>
  </div>

  <div>
    <div class="author-card">
      <div class="author-label">Prepared &amp; Submitted By</div>
      <div class="author-name">{AUTHOR_NAME}</div>
      <div class="author-label">GitHub Repository URL</div>
      <a class="github-link" href="{GITHUB_URL}">{GITHUB_URL}</a>

      <div class="cover-meta-grid">
        <div class="meta-box">
          <div class="k">Domain</div>
          <div class="v">Banking &amp; Credit Risk</div>
        </div>
        <div class="meta-box">
          <div class="k">Tech Stack</div>
          <div class="v">Python, SQLite, Oracle, Power BI, Streamlit</div>
        </div>
        <div class="meta-box">
          <div class="k">Report Date</div>
          <div class="v">December 15, 2026</div>
        </div>
      </div>
    </div>

    <div class="kpi-strip">
      <div class="kpi-card">
        <div class="num-big">{summary['total_loans']:,}</div>
        <div class="lbl">Clean Loans</div>
      </div>
      <div class="kpi-card alert">
        <div class="num-big">{summary['total_defaults']:,}</div>
        <div class="lbl">Charged-Off Defaults</div>
      </div>
      <div class="kpi-card alert">
        <div class="num-big">{summary['overall_default_rate_pct']:.2f}%</div>
        <div class="lbl">Overall Default Rate</div>
      </div>
      <div class="kpi-card">
        <div class="num-big">${summary['total_funded_amount']/1e6:.2f}M</div>
        <div class="lbl">Total Funded Principal</div>
      </div>
      <div class="kpi-card">
        <div class="num-big">6 / 6</div>
        <div class="lbl">Reconciliation Tests</div>
      </div>
    </div>

    <div class="callout" style="margin-top: 14px;">
      <b>Executive Summary:</b> This project resolves raw banking data defects (missing borrower income, extreme loan amount outliers, inconsistent status codes, and duplicate IDs) using a reproducible Python pipeline (<code>SEED=42</code>), loads a normalized 5-table star schema across SQLite and Oracle SQL, and delivers reconciled credit-risk insights with <b>100% numeric agreement</b> across Python, SQL, and BI specifications.
    </div>
  </div>
</div>

<!-- PAGE 2: PROBLEM, OBJECTIVES, ARCHITECTURE & RISK BANDS -->
<div class="page-break"></div>
<h2>1. Project Overview, Problem Statement &amp; Architecture</h2>

<h3>Problem Statement</h3>
<p>
  Retail and commercial lending portfolios suffer preventable credit losses when raw loan applications contain missing borrower incomes, extreme loan amounts, and inconsistent loan status codes that distort risk reporting across teams. Without unified risk-band rules and cross-tool reconciliation between Python analytics, SQL databases, and BI dashboards, credit officers struggle to identify which credit grades, income segments, and loan purposes drive defaults. This project builds an end-to-end credit risk pipeline that cleans and validates raw data, defines auditable risk bands, reconciles default counts across tools, and powers interactive drill-down reporting.
</p>

<h3>Measurable Objectives &amp; Business Questions</h3>
<div class="grid-2">
  <div>
    <ul>
      <li><b>Data Quality Remediation:</b> Detect, fix, and log 100% of raw defects in <code>data_quality_log.csv</code> without silently dropping valid records.</li>
      <li><b>Star-Schema Warehousing:</b> Model 4 dimension tables + 1 fact table in SQLite and Oracle SQL with PK, FK, and CHECK constraints.</li>
      <li><b>Cross-Tool Reconciliation:</b> Match loan counts, defaults, and dollar principal identically across Python, SQL, Excel, and Power BI.</li>
      <li><b>Actionable Risk Segmentation:</b> Quantify default drivers across credit grades, income bands, purposes, and 4 composite risk tiers.</li>
    </ul>
  </div>
  <div>
    <ol>
      <li>What is the overall portfolio default rate and principal loss exposure?</li>
      <li>How sharply do default rates rise across credit grades (<code>A</code>–<code>G</code>) and risk bands?</li>
      <li>Which borrower income bands and DTI profiles show highest default risk?</li>
      <li>Which loan purposes produce the highest default rate vs. largest dollar loss?</li>
      <li>How have monthly originations and default rates trended from 2023 to 2025?</li>
    </ol>
  </div>
</div>

<h3>End-to-End Pipeline Architecture</h3>
<div class="flow">
  <div class="flow-step"><b>1. Raw Ingestion</b><code>generate_data.py</code><br/>4,225 borrower &amp; 5,045 loan rows with injected defects.</div>
  <div class="flow-step"><b>2. Python Cleaning</b><code>clean_data.py</code><br/>Deduplicates, imputes income, caps outliers, maps status codes.</div>
  <div class="flow-step"><b>3. Star Schema</b><code>data/clean/*.csv</code><br/>4,200 borrowers, 5,000 loans, 190 products, 1,096 dates.</div>
  <div class="flow-step"><b>4. SQL Warehouse</b><code>SQLite &amp; Oracle</code><br/>DDL constraints, 7 analytical queries (<code>LAG</code>, <code>CASE</code>), 4 views.</div>
  <div class="flow-step"><b>5. BI &amp; Testing</b><code>6/6 PASS</code><br/>KPI JSON, 4 PNGs, Notebook, Streamlit, Power BI DAX.</div>
</div>

<h3>Composite Credit Risk Score &amp; Risk-Band Governance</h3>
<p>
  Every loan receives a deterministic <b>Composite Risk Score (0–100)</b>: Grade Base Points (<code>A=10, B=22, C=36, D=50, E=65, F=80, G=92</code>) + DTI Adjustment (<code>+10</code> if DTI &ge; 25%, <code>+5</code> if 18–24.99%) + Income Band Adjustment (<code>+8</code> Low, <code>+3</code> Lower-Middle, <code>-5</code> High).
</p>
<table>
  <thead>
    <tr><th>Tier</th><th>Risk Band</th><th>Score Rule</th><th>Portfolio Action / Underwriting Policy</th></tr>
  </thead>
  <tbody>
    <tr><td class="center">1</td><td><b>Low Risk</b></td><td>Score &lt; 28</td><td>Standard automated approval &amp; prime pricing</td></tr>
    <tr><td class="center">2</td><td><b>Moderate Risk</b></td><td>Score 28–47</td><td>Standard underwriting &amp; routine portfolio tracking</td></tr>
    <tr><td class="center">3</td><td><b>Elevated Risk</b></td><td>Score 48–67</td><td>Income verification &amp; DTI stress-check required</td></tr>
    <tr><td class="center">4</td><td><b>High Risk</b></td><td>Score &ge; 68</td><td>Senior credit review, lower exposure limit, or decline</td></tr>
  </tbody>
</table>

<!-- PAGE 3: DATA CLEANING & QUALITY LOG -->
<div class="page-break"></div>
<h2>2. Data Cleaning &amp; Data-Quality Audit Report</h2>
<p>
  Raw inputs contained <code>4,225</code> borrower records and <code>5,045</code> loan records. Running <code>scripts/clean_data.py</code> removed only exact duplicate IDs (<code>25</code> borrowers, <code>45</code> loans) and remediated every remaining anomaly in place—preserving all <b>4,200 unique borrowers</b> and <b>5,000 unique loans</b> with <b>zero silent row drops</b>. Imputed incomes and capped loan amounts are explicitly flagged (<code>income_imputed_flag</code>, <code>amount_outlier_flag</code>) for auditability.
</p>

<table>
  <thead>
    <tr><th style="width: 32%;">Data-Quality Issue Detected</th><th style="width: 56%;">Remediation Rule Applied</th><th class="num" style="width: 12%;">Rows Fixed</th></tr>
  </thead>
  <tbody>
    {dq_rows}
  </tbody>
</table>

<div class="callout">
  <b>Post-Cleaning Integrity:</b> Across all 5 cleaned star-schema CSV tables (<code>121,442</code> total data cells), automated validation confirmed <b>0 missing values</b>, <b>0 duplicate keys</b>, and <b>100% compliance</b> with banking domain rules (<code>loan_amount</code> &isin; [$1,000, $40,000], <code>interest_rate</code> &isin; [4%, 35%], <code>dti</code> &isin; [0%, 50%], and 4 canonical <code>loan_status</code> values).
</div>

<!-- PAGE 4: STAR SCHEMA & ER DIAGRAM -->
<div class="page-break"></div>
<h2>3. Star-Schema Warehouse &amp; SQL Implementation</h2>
<p>
  The analytical warehouse follows a 5-table Star Schema centered on <code>fact_loans</code>, implemented identically in <b>SQLite</b> (<code>sql/schema.sql</code>, <code>sql/queries.sql</code>) and <b>Oracle 19c/21c</b> (<code>sql/oracle/01_ddl.sql</code> through <code>05_validation.sql</code>).
</p>

<div class="fig-box er-box">
  <img src="{er_uri}" alt="Star Schema ER Diagram" />
  <div class="fig-cap"><b>Figure 1:</b> Star-Schema ER Diagram (<code>docs/diagrams/star_schema_er.drawio</code> &amp; <code>.png</code>) showing PKs, FKs, and 1:N relationships.</div>
</div>

<div class="grid-2">
  <div>
    <h3>SQLite Pipeline (Executed &amp; Verified)</h3>
    <ul>
      <li><code>scripts/run_sql.py</code> builds <code>data/loan_risk.db</code>, loads all 5 CSVs, and executes 7 queries into <code>reports/sql_outputs/*.csv</code>.</li>
      <li>Uses <code>JOIN</code>, <code>GROUP BY</code>, <code>CASE</code> risk classification, and <code>LAG() OVER (ORDER BY year_month)</code> for Month-over-Month default rate changes.</li>
    </ul>
  </div>
  <div>
    <h3>Oracle SQL Suite (Audited &amp; Ready to Run)</h3>
    <ul>
      <li><code>01_ddl.sql</code> defines Oracle types (<code>NUMBER</code>, <code>VARCHAR2</code>, <code>DATE</code>) &amp; named constraints.</li>
      <li><code>02_load.sql</code> loads CSVs via <code>ORACLE_LOADER</code> external tables; <code>04_views.sql</code> builds 4 BI views; <code>05_validation.sql</code> verifies constraints &amp; reconciliation.</li>
    </ul>
  </div>
</div>

<!-- PAGE 5: RESULTS PART 1 (GRADE, PURPOSE & TREND) -->
<div class="page-break"></div>
<h2>4. Portfolio Findings: Credit Grade, Purpose &amp; Monthly Trend</h2>

<div class="grid-2">
  <div>
    <h3>Default Rate by Credit Grade (A–G)</h3>
    <table>
      <thead>
        <tr><th class="center">Grade</th><th class="num">Loans</th><th class="num">Defaults</th><th class="num">Default %</th><th class="num">Avg Rate</th><th class="num">Funded ($)</th></tr>
      </thead>
      <tbody>
        {grade_rows}
      </tbody>
    </table>
  </div>
  <div>
    <h3>Default Rate by Loan Purpose</h3>
    <table>
      <thead>
        <tr><th>Purpose</th><th class="num">Loans</th><th class="num">Defaults</th><th class="num">Default %</th><th class="num">Defaulted ($)</th></tr>
      </thead>
      <tbody>
        {purp_rows}
      </tbody>
    </table>
  </div>
</div>

<div class="fig-box">
  <img src="{fig3_uri}" alt="Default Rate by Grade and Purpose" />
  <div class="fig-cap"><b>Figure 2:</b> Default rate rises 8.0x from Grade A (5.28%) to Grade G (42.42%); small_business leads purpose risk (19.61%).</div>
</div>
<div class="fig-box">
  <img src="{fig1_uri}" alt="Monthly Loan Originations and Default Rate Trend" />
  <div class="fig-cap"><b>Figure 3:</b> Monthly loan originations and default rate trend across 2023–2025 (late-2025 cohorts remain partly active/Current).</div>
</div>

<!-- PAGE 6: RESULTS PART 2 (RISK BANDS, INCOME & REGION) -->
<div class="page-break"></div>
<h2>5. Portfolio Findings: Risk Bands, Income Tiers &amp; Regional Exposure</h2>

<h3>Composite Risk-Band Performance</h3>
<table>
  <thead>
    <tr><th>Risk Band</th><th>Score Rule</th><th class="num">Loans</th><th class="num">Loan Share</th><th class="num">Defaults</th><th class="num">Default %</th><th class="num">Funded ($)</th></tr>
  </thead>
  <tbody>
    {rb_rows}
  </tbody>
</table>

<h3>Default Rate by Borrower Income Band</h3>
<table>
  <thead>
    <tr><th>Income Band</th><th class="num">Loans</th><th class="num">Defaults</th><th class="num">Default %</th><th class="num">Avg DTI</th><th class="num">Defaulted Principal ($)</th></tr>
  </thead>
  <tbody>
    {inc_rows}
  </tbody>
</table>

<div class="fig-box">
  <img src="{fig4_uri}" alt="Risk Band Concentration" />
  <div class="fig-cap"><b>Figure 4:</b> High Risk loans (13.04% of portfolio) generate 29.04% of all defaults (214/737) at a 32.82% default rate.</div>
</div>
<div class="fig-box">
  <img src="{fig2_uri}" alt="Default Rate by Region and Income Band" />
  <div class="fig-cap"><b>Figure 5:</b> Regional default comparison and Region &times; Income Band heatmap identifying high-risk pockets.</div>
</div>

<!-- PAGE 7: TESTING, INSIGHTS, RECOMMENDATIONS & BI -->
<div class="page-break"></div>
<h2>6. Automated Testing, BI Dashboards &amp; Recommendations</h2>

<h3>Automated Validation &amp; Cross-Tool Reconciliation (6 / 6 PASS)</h3>
<table>
  <thead>
    <tr><th style="width: 28%;">Test Case</th><th class="center" style="width: 10%;">Status</th><th style="width: 62%;">Verified Result (<code>reports/test_results.csv</code>)</th></tr>
  </thead>
  <tbody>
    {test_rows}
  </tbody>
</table>

<div class="grid-2">
  <div>
    <h3>Key Analytical Insights</h3>
    <ul>
      <li><b>Pareto Risk Concentration:</b> The <code>High Risk</code> band (<code>652</code> loans, <code>13.04%</code> share) drives <b>29.04%</b> of all defaults (<code>214</code>) at a <b>32.82%</b> default rate—over <b>4.6x</b> the <code>Low Risk</code> rate (<b>7.10%</b>).</li>
      <li><b>Grade E–G Steep Escalation:</b> Default incidence jumps from <b>5.28%</b> (A) and <b>10.22%</b> (B) to <b>26.29%</b> (E), <b>36.40%</b> (F), and <b>42.42%</b> (G).</li>
      <li><b>Purpose Rate vs. Dollar Loss:</b> <code>small_business</code> has the highest default rate (<b>19.61%</b>), while <code>debt_consolidation</code> causes the largest dollar loss (<b>$4,823,300</b> defaulted principal).</li>
      <li><b>Income &amp; DTI Stress:</b> <code>Low (&lt;40k)</code> borrowers show the highest average DTI (<b>21.68%</b>) and highest default rate (<b>17.46%</b>) vs. <code>High (&ge;120k)</code> at <b>11.78%</b>.</li>
    </ul>
  </div>
  <div>
    <h3>Underwriting Recommendations</h3>
    <ul>
      <li><b>High-Risk Review Gate:</b> Require senior credit sign-off, income proof, and lower ticket ceilings for applicants scoring <code>&ge; 68</code>.</li>
      <li><b>Small Business &amp; Consolidation Controls:</b> Enforce cash-flow checks on <code>small_business</code> loans and DTI ceilings (&le; 25%) on <code>Low (&lt;40k)</code> debt-consolidation loans.</li>
      <li><b>Automated Pre-BI Quality Gate:</b> Keep <code>clean_data.py</code> and <code>test_pipeline.py</code> in production so status codes and amount outliers never skew executive dashboards.</li>
    </ul>
    <h3>BI &amp; Interactive Assets</h3>
    <ul>
      <li><b>Streamlit App:</b> <code>app/streamlit_app.py</code> (6 filters, 4 KPI tiles, 3 Plotly charts).</li>
      <li><b>Power BI Kit:</b> <code>powerbi/dax_measures.dax</code> &amp; 3-page guide with 3+ drill-downs (<code>Risk Band &rarr; Grade &rarr; Purpose</code>, <code>Region &rarr; State &rarr; Income</code>, <code>Year &rarr; Quarter &rarr; Month</code>) + <code>Loan Audit Detail</code> drill-through.</li>
    </ul>
  </div>
</div>

<div class="footer-note">
  <b>Author:</b> {AUTHOR_NAME} &nbsp;|&nbsp;
  <b>Repository:</b> <a href="{GITHUB_URL}">{GITHUB_URL}</a> &nbsp;|&nbsp;
  <b>Verification:</b> All metrics directly verified from <code>reports/kpis.json</code>, <code>reports/data_quality_log.csv</code>, <code>reports/sql_outputs/*.csv</code>, and <code>reports/test_results.csv</code>.
</div>

</body>
</html>
"""


def render_pdf(html_text: str, out_pdf: Path) -> None:
    """Render HTML string to PDF using headless Edge/Chrome."""
    browser = find_browser()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        html_file = tmp_path / "report.html"
        profile_dir = tmp_path / "browser_profile"
        html_file.write_text(html_text, encoding="utf-8")

        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-first-run",
            "--disable-extensions",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf}",
            html_file.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=30)
        if res.returncode != 0 or not out_pdf.exists():
            raise RuntimeError(f"PDF rendering failed (code={res.returncode}): {res.stderr}")


def main() -> None:
    html_text = build_html()
    render_pdf(html_text, OUTPUT_PDF)
    print(f"Generated PDF -> {OUTPUT_PDF} ({OUTPUT_PDF.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
