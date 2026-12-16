# 4.6 Loan Default Analysis and Risk Dashboard

## Problem Statement
Retail and commercial lending portfolios suffer preventable credit losses when raw loan applications contain missing borrower incomes, extreme loan amounts, and inconsistent loan status codes that distort risk reporting across tools. This project cleans and validates raw loan data in Python, models a 5-table star schema across SQLite and Oracle SQL, reconciles default counts identically across Python and SQL, and delivers risk-band analytics, draw.io/PNG ER diagrams, and interactive drill-down dashboards.

## Key Results (Verified & Reconciled Across Python & SQLite)
- **Portfolio Volume & Exposure:** `5,000` unique loans (`4,200` borrowers) totaling `\$81,160,149.00` in funded principal.
- **Reconciled Default Count & Rate:** `737` defaults (`Charged Off`) -> **14.74%** overall default rate (**16.32%** across `4,515` completed loans), representing **\$11,631,600.00** in defaulted principal (**14.33%** principal loss rate).
- **Credit Grade Risk Spread:** Default rates climb monotonically from **5.28%** (Grade A) to **42.42%** (Grade G).
- **Income & Purpose Drivers:** `Low (<40k)` borrowers default at **17.46%** vs. **11.78%** for `High (>=120k)`; `small_business` leads purposes at **19.61%**, while `debt_consolidation` holds the largest defaulted principal (**\$4,823,300**).
- **Risk-Band Concentration:** `High Risk` loans (`13.04%` of volume) generate **29.04%** of all defaults (`214` defaults at a **32.82%** default rate).
- **Automated Quality & Reconciliation:** `6/6` verification checks in `tests/test_pipeline.py` **PASS**.

## Folder Structure
```text
defualt risk detector/
├── app/
│   └── streamlit_app.py                # Interactive Streamlit dashboard (4 KPIs + 3 charts)
├── data/
│   ├── raw/                            # Raw synthetic datasets with injected anomalies (seed=42)
│   ├── clean/                          # Cleaned star-schema CSVs (fact_loans + 4 dim_* tables)
│   └── loan_risk.db                    # Populated SQLite database
├── docs/
│   ├── diagrams/
│   │   ├── star_schema_er.drawio       # Editable draw.io star-schema ER diagram
│   │   └── star_schema_er.png          # High-resolution PNG ER diagram export
│   ├── 01_problem_synopsis_srs.md      # Problem, KPIs, Synopsis, SRS, public dataset links
│   ├── 02_data_dictionary_and_schema.md# Excel-ready Data Dictionary & ER schema notes
│   ├── 03_data_quality_report.md       # Data-quality audit summary
│   ├── 04_power_bi_and_excel_guide.md  # Power BI & Excel Power Query implementation guide
│   ├── 05_final_report_and_insights.md # Formal final report & underwriting recommendations
│   └── 06_final_submission_checklist.md# Verified vs. manual external-tool checklist
├── notebooks/
│   └── loan_default_analysis.ipynb     # Narrative Jupyter notebook with EDA & insights
├── powerbi/
│   ├── dax_measures.dax                # Validated DAX measures for Power BI Desktop
│   └── PowerBI_Build_and_Reconciliation_Guide.md # Step-by-step .pbix build & reconciliation guide
├── reports/
│   ├── figures/                        # 4 analytical PNG charts
│   ├── sql_outputs/                    # 7 CSV exports from sql/queries.sql
│   ├── data_quality_log.csv            # Row-level cleaning audit log
│   ├── kpis.json                       # Portfolio & segment KPIs
│   └── test_results.csv                # Automated PASS/FAIL reconciliation report
├── scripts/
│   ├── generate_data.py                # Fixed-seed raw data generator
│   ├── clean_data.py                   # Cleaning, risk scoring & star-schema builder
│   ├── run_sql.py                      # SQLite schema loader & query runner
│   ├── compute_kpis.py                 # KPI JSON & PNG chart generator
│   └── generate_er_diagram.py          # Generates draw.io XML + PNG ER diagram
├── sql/
│   ├── schema.sql                      # SQLite Star Schema DDL
│   ├── queries.sql                     # 7 SQLite queries (JOIN, GROUP BY, CASE, LAG)
│   └── oracle/                         # Oracle 19c/21c DDL, Loader, Queries, Views & Validation
│       ├── 01_ddl.sql
│       ├── 02_load.sql
│       ├── 03_queries.sql
│       ├── 04_views.sql
│       ├── 05_validation.sql
│       └── README_oracle_execution.md
├── tests/
│   └── test_pipeline.py                # 6 automated validation & cross-tool reconciliation checks
├── requirements.txt
└── README.md
```

## How to Run in 5 Steps
1. **Generate raw datasets:** `python scripts/generate_data.py`
2. **Clean data & build star schema:** `python scripts/clean_data.py`
3. **Create SQLite DB & run SQL queries:** `python scripts/run_sql.py`
4. **Compute KPIs, PNG charts & ER diagram:** `python scripts/compute_kpis.py` and `python scripts/generate_er_diagram.py`
5. **Run verification tests:** `python tests/test_pipeline.py` *(optional dashboard: `streamlit run app/streamlit_app.py`)*

## External Tool Execution Notes (Manual Steps)
- **Power BI Desktop (`.pbix`):** Power BI Desktop is required to save binary `.pbix` files. Follow [powerbi/PowerBI_Build_and_Reconciliation_Guide.md](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/powerbi/PowerBI_Build_and_Reconciliation_Guide.md) with [powerbi/dax_measures.dax](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/powerbi/dax_measures.dax) to assemble and save `powerbi/Loan_Default_Risk_Dashboard.pbix`.
- **Oracle Database:** Live execution requires an Oracle instance (Oracle XE / SQL Developer). Follow [sql/oracle/README_oracle_execution.md](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/README_oracle_execution.md) to run `01_ddl.sql` through `05_validation.sql`.

## Data Source & Assumptions
- **Data Source:** Reproducible synthetic banking portfolio (`SEED=42`, `5,045` raw loan rows, `4,225` raw borrower rows) modeled on public LendingClub, Give Me Some Credit, and SBA 7(a) schemas.
- **Key Assumptions:** Only `loan_status == 'Charged Off'` counts as defaulted (`is_default = 1`); extreme loan amounts `> $50,000` are capped at `$40,000` policy max; missing/non-positive incomes are imputed using `(region, home_ownership)` medians rather than dropped.
