# CV and interview
Use after demonstrating the actual system locally.
- Integrated nine academic finance analytics modules using Python and SQLite, preserving source lineage and separating historical disclosures from hypothetical scenarios.
- Curated financial KPIs using explicit schema mappings and reconciled mirrored CSV and database datasets to prevent duplicate observations.
- Developed a searchable financial research terminal and independent DCF, SIP and sensitivity calculators; prepared Power BI import model for cross-module navigation.
Add Power BI report development only after building and verifying the actual report.

What is the difference between imported records and curated KPIs? Raw records include mirrored tables, input contexts and multiple scenarios. The curated layer selects canonical datasets and explicitly mapped values, so raw record counts are not unique financial observations.
Why not sum all KPIs? Units, accounting bases, scenarios and dates differ. A sum would have no interpretable financial meaning.
Is it generative AI? No. The current terminal uses deterministic filtering and independent numerical calculators, although AI assisted development and earlier modules include statistical/ML models.
