# Power BI master dashboard — local build
Use Power BI Desktop > Get Data > Text/CSV. Import output/curated_kpis.csv as KPIs, output/kpi_coverage.csv as Coverage, output/mapping_checks.csv as Checks. Set module_id and row_number to whole numbers, value to decimal number, all provenance/context fields to text. Inspect preview and encoding. Do not create automatic relationships between facts; use independent coverage and checks pages. Keep source path and row number visible on drill-through/detail.

Suggested DAX measures (one at a time):
```DAX
Mapped observations = COUNTROWS(KPIs)
Modules represented = DISTINCTCOUNT(KPIs[module_id])
Selected observation = IF(HASONEVALUE(KPIs[source_id]) && HASONEVALUE(KPIs[row_number]) && HASONEVALUE(KPIs[metric]) && COUNTROWS(KPIs)=1, SELECTEDVALUE(KPIs[value]), BLANK())
Mapping warnings = CALCULATE(COUNTROWS(Checks), Checks[status] = "WARN")
```
Pages: integration overview (coverage table and observations count by module); research explorer (slicers module, context, basis, metric, period, scenario; table with value/unit/source); nine module detail pages (filter page by module, never mix units in a chart); mapping QA (Checks). Use table visuals with Don't summarize on value. Avoid summing insurance premium across differing bases, multiple scenarios, repeated time periods, ratios and valuations. For chart comparisons choose a single metric and unit with compatible context, period and scenario. Save PBIX locally after refresh and visual verification. No PBIP/PBIX supplied or native rendering claim. 
