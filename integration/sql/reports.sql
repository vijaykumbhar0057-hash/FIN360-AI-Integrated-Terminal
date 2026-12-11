-- Run only against the local Module 10 output/terminal.sqlite.
SELECT * FROM modules ORDER BY module_id;
SELECT module_id, status, COUNT(*) AS datasets, SUM(row_count) AS rows FROM sources GROUP BY module_id,status;
SELECT module_id,metric,entity,period,unit,basis,value FROM metrics ORDER BY module_id,metric,entity,period;
SELECT * FROM checks WHERE status <> 'PASS';
SELECT m.*,s.relative_path,s.dataset,s.sha256 FROM metrics m JOIN sources s USING(source_id);
-- No cross-company SUM across differently defined metrics, periods or units.
