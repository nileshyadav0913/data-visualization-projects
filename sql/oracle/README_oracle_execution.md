# Oracle Database Execution & Validation Guide

> **Important Status Note:** Oracle SQL scripts (`01_ddl.sql`–`05_validation.sql`) have been audited for Oracle 19c/21c syntax, datatypes, constraints, and exact CSV column alignment. Live execution requires an Oracle Database instance (e.g., Oracle XE 21c, Oracle Free 23ai, or university Oracle server), which is not installed in this local environment.

---

## Step-by-Step Execution (SQL Developer or SQL*Plus)

### Step 1: Create the Oracle Directory Object (as `SYS` or DBA user, once)
```sql
CREATE OR REPLACE DIRECTORY LOAN_CLEAN_DIR AS 'C:\Users\nilesh yadav\Desktop\defualt risk detector\data\clean';
GRANT READ, WRITE ON DIRECTORY LOAN_CLEAN_DIR TO YOUR_USERNAME;
```
*(If you do not have `CREATE ANY DIRECTORY` privileges on a shared college Oracle server, skip `02_load.sql` External Tables and instead right-click each table in Oracle SQL Developer -> **Import Data...** -> select the CSVs in this exact order: `dim_borrower.csv`, `dim_loan_product.csv`, `dim_risk_band.csv`, `dim_date.csv`, `fact_loans.csv`.)*

### Step 2: Run the DDL Script
Execute [01_ddl.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/01_ddl.sql) (in SQL Developer, press **F5 / Run Script**):
- Creates `dim_borrower`, `dim_loan_product`, `dim_risk_band`, `dim_date`, and `fact_loans` with named Primary Keys (`pk_*`), Foreign Keys (`fk_*`), Unique constraints (`uq_*`), and `CHECK` constraints (`chk_*`).

### Step 3: Load Cleaned Data
Execute [02_load.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/02_load.sql):
- Seeds `dim_risk_band` (`4` rows) and loads `dim_borrower` (`4,200`), `dim_loan_product` (`190`), `dim_date` (`1,096`), and `fact_loans` (`5,000`) via `ORACLE_LOADER` external tables with `REJECT LIMIT 0`.

### Step 4: Create Views & Run Business Queries
1. Execute [04_views.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/04_views.sql) to create the 4 reporting views.
2. Execute [03_queries.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/03_queries.sql) (`Q1`–`Q7`).

### Step 5: Run Constraint & Reconciliation Validation
Execute [05_validation.sql](file:///c:/Users/nilesh%20yadav/Desktop/defualt%20risk%20detector/sql/oracle/05_validation.sql) and verify:
- All constraints in `USER_CONSTRAINTS` show `STATUS = 'ENABLED'` and `VALIDATED = 'VALIDATED'`.
- `duplicate_pks = 0` and all `orphan_* = 0`.
- `reconciliation_status` prints **`PASS - MATCHED PYTHON & SQLITE`** (`5,000` loans, `737` defaults, `14.74%` overall default rate, `$81,160,149.00` total funded, `$11,631,600.00` defaulted principal).
