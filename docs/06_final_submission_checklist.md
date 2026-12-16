# Final Submission Checklist — 4.6 Loan Default Analysis and Risk Dashboard

## 1. Deliverables Audit (Project 4.6 "Must Submit" + Prompts 1–17)

| # | Deliverable | File(s) in Workspace | Status | Verification Notes |
| :-: | :--- | :--- | :--- | :--- |
| 1 | Problem Statement, KPIs, Synopsis & SRS | `docs/01_problem_synopsis_srs.md` | **VERIFIED** | Includes 3-sentence problem, 4 objectives, 5 business questions, KPI & risk-band formulas, 3 public dataset references, 6-week plan, and SRS (`FR1–FR7`, `NFR1–NFR5`). |
| 2 | Data Dictionary & Schema Design | `docs/02_data_dictionary_and_schema.md` | **VERIFIED** | Excel-ready data dictionary covering raw + star-schema tables and SQLite vs. Oracle DDL notes. |
| 3 | ER / Star-Schema Diagram (draw.io + PNG) | `docs/diagrams/star_schema_er.drawio`, `docs/diagrams/star_schema_er.png`, `scripts/generate_er_diagram.py` | **VERIFIED** | Valid draw.io XML parsed cleanly; PNG visually inspected with PK/FK labels and 1:N crow's-foot connectors. |
| 4 | Raw & Cleaned Datasets | `data/raw/*.csv`, `data/clean/*.csv` | **VERIFIED** | `4,225 -> 4,200` borrowers; `5,045 -> 5,000` loans (`SEED=42`); 0 missing values across 121,442 clean cells. |
| 5 | Python Cleaning Script & Quality Report | `scripts/clean_data.py`, `reports/data_quality_log.csv`, `docs/03_data_quality_report.md` | **VERIFIED** | All 15 anomaly types logged with `rows_affected` (210 missing income, 25 <=0 income, 35 loan amount outliers, 420 status codes, 70 duplicates, etc.). |
| 6 | Python Notebook & Charts | `notebooks/loan_default_analysis.ipynb`, `scripts/compute_kpis.py`, `reports/kpis.json`, `reports/figures/*.png` | **VERIFIED** | Notebook JSON + Python AST valid; 4 PNG charts generated; KPIs match SQLite outputs. |
| 7 | SQLite Database & 7 Analytical Queries | `sql/schema.sql`, `sql/queries.sql`, `scripts/run_sql.py`, `data/loan_risk.db`, `reports/sql_outputs/*.csv` | **VERIFIED** | `5,000` loans, `737` defaults (`14.74%`), `\$81,160,149.00` funded, `\$11,631,600.00` defaulted principal reconciled. |
| 8 | Oracle SQL Scripts (DDL, Load, Queries, Views, Validation) | `sql/oracle/01_ddl.sql`, `02_load.sql`, `03_queries.sql`, `04_views.sql`, `05_validation.sql`, `README_oracle_execution.md` | **AUDITED — REQUIRES MANUAL ORACLE RUN** | Scripts audited for Oracle 19c/21c datatypes, constraints, and CSV column order. No Oracle DB server/SQL*Plus is installed locally; run `01`->`02`->`04`->`03`->`05` on your Oracle instance. |
| 9 | Power BI Dashboard (`.pbix`) & DAX Assets | `powerbi/dax_measures.dax`, `powerbi/PowerBI_Build_and_Reconciliation_Guide.md`, `docs/04_power_bi_and_excel_guide.md` | **ASSETS READY — REQUIRES MANUAL `.pbix` SAVE** | Complete DAX measures, 3-page layout, slicers, 3 drill-down hierarchies, 1 drill-through page, and reconciliation checkpoints provided. Power BI Desktop is not installed locally to compile binary `Loan_Default_Risk_Dashboard.pbix`. |
| 10 | Streamlit Interactive Dashboard | `app/streamlit_app.py` | **CODE VERIFIED — OPTIONAL RUNTIME INSTALL** | Python AST valid; requires `pip install streamlit` before running `streamlit run app/streamlit_app.py`. |
| 11 | Automated Reconciliation Tests | `tests/test_pipeline.py`, `reports/test_results.csv` | **VERIFIED (`6/6 PASS`)** | Confirms unique keys, zero nulls, valid ranges, referential integrity, and exact Python-to-SQLite reconciliation. |
| 12 | Insights Summary, Final Report & README | `docs/05_final_report_and_insights.md`, `README.md` | **VERIFIED** | All cited metrics trace directly to `reports/kpis.json`, `reports/data_quality_log.csv`, and `reports/sql_outputs/*.csv`. |

---

## 2. Manual Completion Actions Before Final Turn-In
1. **Oracle Database Verification:** Connect to Oracle XE / SQL Developer, follow [README_oracle_execution.md](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/README_oracle_execution.md) to run `01_ddl.sql` through `05_validation.sql`, and confirm `reconciliation_status = 'PASS - MATCHED PYTHON & SQLITE'`.
2. **Power BI Desktop `.pbix` Creation:** Open Power BI Desktop, follow [PowerBI_Build_and_Reconciliation_Guide.md](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/powerbi/PowerBI_Build_and_Reconciliation_Guide.md) using `data/clean/*.csv` and [dax_measures.dax](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/powerbi/dax_measures.dax), verify `5,000` loans / `737` defaults / `14.74%`, and save as `powerbi/Loan_Default_Risk_Dashboard.pbix`.
