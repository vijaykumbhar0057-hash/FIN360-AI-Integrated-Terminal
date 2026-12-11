# FIN360 AI | Module 10 — Integrated Financial Intelligence Terminal

Independent educational integration project. Read-only discovery of existing FIN360 Modules 1–9, with a new central SQLite database, provenance manifest, local dashboard, KPI search, scenario calculator, and CSV exports for Excel and Power BI. Not a production investment terminal, audit, credit decision, insurance quote or financial advice.

## Windows quick start
Close any active FIN360 pipelines and Power BI reports using source databases. Download the ZIP into Downloads. First installation only, open Windows CMD:

```bat
python -m zipfile -e "%USERPROFILE%\Downloads\FIN360_Module10_Final_Complete_Project.zip" "C:\FIN360_AI" && call "C:\FIN360_AI\FIN360_Module10_Final\START_FIN360_M10.bat"
```

If the destination already exists, back up your Module 10 edits before extracting again. Subsequent runs: `C:\FIN360_AI\FIN360_Module10_Final\START_FIN360_M10.bat`. Python 3.10+ standard library only. The command runs tests on temporary fixtures, imports eligible closed source outputs, writes Module 10 outputs, and opens an offline HTML dashboard. A missing module produces a warning/coverage gap; it is not treated as a zero value or as successful validation. No previous launcher configuration, Git repository, financial model, CSV or database is intentionally edited.

## What is implemented

| Stage | Implementation | Status |
|---|---|---|
| 1 | Folder discovery and path overrides | Fixture-tested; local inventory pending |
| 2 | Central SQLite schema | Tested |
| 3 | CSV/SQLite ingestion with SHA-256 source manifest and row reconciliation | Tested on fixtures |
| 4 | Explicit KPI mapping; limited automatic M9 public disclosure schema adapter | Tested on fixtures; other modules need schema review |
| 5 | Local company/metric/dataset lookup | Tested |
| 6 | Risk data discovery and metadata access | Partial; not a combined enterprise risk score |
| 7 | Deterministic research lookup, not an LLM | Tested |
| 8 | Simple one-variable percentage sensitivity | Tested; not full forecasting |
| 9 | Markdown integration report and CSV summaries | Tested |
| 10 | Power BI import CSVs and DAX examples | Native Power BI build pending |
| 11 | Searchable offline terminal | Generated; local browser/desktop launcher verification pending |
| 12 | 27 automated fixture tests and Windows startup package | Tests passed in Linux; Windows integration pending |

## Design and limits
- Discovery searches top-level directories of `C:\FIN360_AI`; multiple candidate folders are ambiguous until configured. Modules 5 and 7 titles are read from local README when available; otherwise no invented title.
- Only generated-output folders and root SQLite files are candidates. Input/data, raw, legacy, tests, documentation, repositories and backups are excluded. Unsupported layouts or output folder names may need an adapter. Excel and PBIX are not parsed. Existing original pipelines are not executed.
- CSV and SQLite sources may duplicate observations; raw records remain separately attributed. Never sum all imported datasets. A narrow M9 adapter recognizes the ICICI Lombard/LIC FY25–FY26 public-disclosure schema from the supplied dashboard, with matching basis text. If multiple qualifying sources conflict, mapping is skipped. No general financial field guessing. Other KPI definitions require review of the actual source tables. Unit and accounting basis must be explicit.
- Source files are read only; SQLite with journal sidecars is skipped; files hashed before and after reading. Close all writers first. No guarantee against malicious source files. Caps: 32 MiB/file, 200 SQLite tables, 10,000 rows/dataset, 100,000 rows total, 100 columns, 4,096 characters/cell. Ineligible or oversized datasets can be absent or marked skipped. No partial dataset import due to row caps.
- Sensitive-looking headers and filenames are excluded by a heuristic; this is not a privacy guarantee. Other data could still contain private information. Keep all output local. Do not publish the SQLite DB, local config, generated CSVs or reports. Review source-only code and tests before GitHub publication. No automatic Git action.
- Source hashes establish snapshot identity, not authenticity or regulatory compliance. Original calculations are not independently rerun. Source data may be stale and duplicated. Raw JSON values preserve source representation except omitted binary values. Exported metadata CSVs escape formula-like strings.

## Local output
`output/terminal.sqlite`, `modules.csv`, `sources.csv`, `coverage.csv`, `metrics.csv`, `checks.csv`, `report.md`, `dashboard.html`.

```bat
python terminal.py ask "LIC"
python terminal.py ask "solvency"
python terminal.py shock 100000 -15
```

See `docs/LEARNING_GUIDE.md`, `docs/INSTALL.md`, `powerbi/IMPORT.md`, `sql/reports.sql` and the test suite. This module's tests use isolated temporary fixtures, including example M9 figures transcribed from the provided PDF; they do not run against the user's actual Windows installation.

## Integration fix (local folder audit)
Explicit paths select the Stage 12 folder and final folders for Modules 2–9. Stage 12 alone permits generated `data/output` files. All other original input exclusions remain. Review per-module coverage warnings and `output/schema_inventory.csv` (metadata only; inspect before sharing). The original 27 tests plus 5 regression tests run on fixtures, not real Windows datasets.
