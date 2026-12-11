# FIN360 AI Module 10 — Curated analytics upgrade
Independent educational portfolio. No investment, insurance or lending recommendation. This additive upgrade reads the existing terminal.sqlite in read-only mode. It does not install or modify Modules 1–9, the prior Module 10 installation or the launcher. Close any active Module 10 rebuild before running. Python 3.10+ standard library; browser required for the terminal.

## Windows CMD
Download the ZIP into Downloads, then:
```bat
python -m zipfile -e "%USERPROFILE%\Downloads\FIN360_M10_Analytics_Upgrade.zip" "C:\FIN360_AI" && call "C:\FIN360_AI\FIN360_M10_Analytics_Upgrade\START_ANALYTICS.bat"
```
Rerun START_ANALYTICS.bat after refreshing the original Module 10 database. Do not use an old output if the run fails. The output folder is opened on success. Send mapping_checks.csv and kpi_coverage.csv for review, not the full database. No live data service, LLM or remote server is used.

## Scope and verification
18 selected exact SQLite dataset schemas across all nine modules were checked against the supplied schema inventory; 51 field mappings, with contexts and explicit units. The source path, row number and SHA256 are retained. If a same-name CSV mirror exists, compare its full schema and ordered contents (numeric tolerance 1e-10 relative, 1e-12 absolute); mismatch withholds the whole mapping. This is conservative and can reject harmless reordering. It does not remove original records or deduplicate unrelated datasets. No automatic summing of metrics. Historical/model/synthetic classification is a proposed mapping from project documentation, subject to local semantic review; M1 financials conservatively marked model-derived including actual rows, raw scenario and period retained. Insurance premium definitions remain company-specific. Missing numeric fields are omitted, not set to zero. No cross-module company aggregates. Units for unestablished columns omitted. Seven tests with synthetic fixtures cover arithmetic, read-only access, missing sources, mirror discrepancy and canonical selection. Actual data values and Power BI rendering require local verification. Schema match alone is not financial validation.

## Learning guide
DCF = sum of discounted annual FCFF + discounted terminal value. Terminal value = last FCFF × (1+g)/(WACC−g); WACC must exceed g. The example uses annual year-end flows, excludes debt and cash bridge, and returns enterprise value, not share price. SIP = monthly contribution × ((1+r)^n−1)/r where r=(1+annual effective return)^(1/12)−1 and n=years×12. At zero return use monthly contribution × n. Both calculators are independent examples, not updates to earlier module models. Research search filters curated rows by module, basis, metric or keyword. No generated facts. All original datasets remain in the previous terminal.

## Outputs
curated_kpis.csv, mapping_checks.csv, kpi_coverage.csv, research_report.md, terminal.html. Native Power BI is not built here; see powerbi/IMPORT.md for a manual master report. Existing launcher integration is not attempted without inspecting its actual local registration schema. Source-only GitHub publication: exclude output/, local databases, input documents, backups and screenshots that expose sensitive data; review source rights before publication.
