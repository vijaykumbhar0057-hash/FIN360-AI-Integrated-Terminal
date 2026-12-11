# FIN360 AI — Integrated Financial Intelligence Terminal | Module 10
Postgraduate Finance academic portfolio integrating nine independent research modules using read-only CSV/SQLite ingestion, source hashing, explicit financial KPI definitions, duplicate-mirror reconciliation and local scenario calculators. Historical disclosures, model-derived estimates and synthetic cases remain separate. No live market feed, generative AI, production financial advice, audit or regulatory certification.

## Architecture
Modules 1–9 → `integration/pipeline.py` → central SQLite and provenance → `analytics/analytics.py` → curated CSV and searchable HTML → optional Power BI report. The separate source-only repository does not include the original modules, actual input workbooks, databases, outputs or PBIX. The full local installation is required for actual financial reproduction. The code is AI-assisted and should be described as such.

## Test the code
From the repository root run `python -m unittest discover -s integration/tests -v`, then separately `python -m unittest discover -s analytics/tests -v`. These are fixture tests; they do not audit actual company disclosures. Do not combine test directories because their module names and local imports differ. Read the component READMEs for scope and original installation steps.

## Local evidence
User-supplied integration reports recorded 9/9 connected modules, 362 imported dataset instances, 52,055 imported record instances (may duplicate underlying observations), 18/18 passing curated mappings and 268 curated KPI observations across 50 module-level metric counts. These are technical snapshot counts, not an assurance of financial accuracy. Actual Power BI and launcher rendering are verified separately by the user.

## Power BI dashboard gallery

Actual 12-page Power BI Desktop report export. The integrated report contains 268 curated observations, 50 module-level metric counts and 18 passed mapping checks across nine source modules. These are historical disclosures and separate educational model cases, not a live market feed or independent financial audit.

### 01. Executive Financial Intelligence
![Executive Financial Intelligence](screenshots/01_executive_overview.png)

### 02. Financial Modelling and Valuation
![Financial Modelling and Valuation](screenshots/02_financial_valuation.png)

### 03. Credit Risk Intelligence
![Credit Risk Intelligence](screenshots/03_credit_risk.png)

### 04. Asset Management and Portfolio Risk
![Asset Management and Portfolio Risk](screenshots/04_asset_management.png)

### 05. Treasury and Forex
![Treasury and Forex](screenshots/05_treasury_forex.png)

### 06. Financial Planning and Analysis
![Financial Planning and Analysis](screenshots/06_financial_planning.png)

### 07. Investment Banking
![Investment Banking](screenshots/07_investment_banking.png)

### 08. Wealth Management
![Wealth Management](screenshots/08_wealth_management.png)

### 09. Accounting and Audit
![Accounting and Audit](screenshots/09_accounting_audit.png)

### 10. Insurance and Actuarial Analytics
![Insurance and Actuarial Analytics](screenshots/10_insurance_analytics.png)

### 12. Data Quality and Validation
![Data Quality and Validation](screenshots/12_data_validation.png)

The research explorer (page 11) is included in the local screenshot package but omitted from this default gallery because it exposes source lineage fields. Review all screenshots for publication permissions before uploading.
