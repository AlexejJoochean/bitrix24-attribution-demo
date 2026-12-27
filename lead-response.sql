-- SQLite 3. Run check_response.py next to the two CSV files.
-- One row per request. Timestamps use Minsk local time (UTC+3).
-- Dates have minute precision in this teaching dataset.
WITH observed AS (
  SELECT lead_id, source,
         CAST((strftime('%s', first_attempt_at) - strftime('%s', submitted_at)) / 60 AS INTEGER) AS minutes,
         CASE WHEN first_payment_at >= submitted_at
                AND datetime(first_payment_at) <= datetime(submitted_at, '+14 days')
              THEN 1 ELSE 0 END AS paid
  FROM leads
  WHERE submitted_at >= '2026-11-02' AND submitted_at < '2026-11-30'
    AND datetime(submitted_at,'+14 days') <= datetime('2026-12-14 10:30')
), by_channel AS (
  SELECT source,
         COUNT(*) AS leads,
         SUM(paid) AS paying,
         SUM(CASE WHEN minutes IS NULL THEN 1 ELSE 0 END) AS missing,
         SUM(CASE WHEN minutes BETWEEN 0 AND 15 THEN 1 ELSE 0 END) AS fast,
         SUM(CASE WHEN minutes BETWEEN 0 AND 15 THEN paid ELSE 0 END) AS fast_paid,
         SUM(CASE WHEN minutes > 15 THEN 1 ELSE 0 END) AS late,
         SUM(CASE WHEN minutes > 15 THEN paid ELSE 0 END) AS late_paid
  FROM observed
  GROUP BY source
), weights AS (
  SELECT 1.0 * SUM(fast) / NULLIF(SUM(fast+late),0) AS w, MIN(fast)>0 AND MIN(late)>0 AS complete
  FROM by_channel
)
SELECT source, leads, paying, missing, fast, fast_paid, late, late_paid,
       ROUND(100.0*paying/NULLIF(leads,0),2) AS observed_pct,
       ROUND(100.0*fast_paid/NULLIF(fast,0),2) AS fast_pct,
       ROUND(100.0*late_paid/NULLIF(late,0),2) AS late_pct,
       CASE WHEN complete THEN ROUND(100.0*(w*fast_paid/NULLIF(fast,0) +
                                  (1-w)*late_paid/NULLIF(late,0)),2) END AS common_mix_pct
FROM by_channel CROSS JOIN weights
ORDER BY source DESC;
