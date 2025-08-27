-- Top 10 vendors by concentration
SELECT v.vendor_name, COUNT(a.asset_id) AS asset_count, AVG(a.criticality) AS avg_crit
FROM vendors v
LEFT JOIN assets a ON a.vendor_id = v.vendor_id
GROUP BY v.vendor_id
ORDER BY asset_count DESC
LIMIT 10;

-- Monthly incident counts
SELECT SUBSTR(date,1,7) AS month, COUNT(*) AS incidents
FROM incidents
GROUP BY month
ORDER BY month;

SELECT a.asset_id, a.system_name, a.criticality, a.patch_latency_days, a.exposure_score, a.internet_facing
FROM assets a
ORDER BY (a.criticality * 0.5 + a.exposure_score * 0.3 + a.patch_latency_days/30.0 * 0.2) DESC
LIMIT 25;
