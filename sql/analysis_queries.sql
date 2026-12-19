-- name: snapshot
-- Reconcile only previously established full-file totals.
SELECT count(*) AS accounts, count(*) FILTER (WHERE churned) AS departures,
       round(100 * avg(churned::int), 4) AS churn_pct,
       count(*) FILTER (WHERE total_charges IS NULL) AS missing_totals
FROM churn.customer;

-- name: overview
SELECT count(*) AS accounts, count(*) FILTER (WHERE churned) AS departures,
       count(*) FILTER (WHERE NOT churned) AS retained,
       round(100 * avg(churned::int), 4) AS churn_pct,
       sum(monthly_charges) AS monthly_billed,
       sum(monthly_charges) FILTER (WHERE churned) AS departed_monthly,
       sum(monthly_charges) FILTER (WHERE NOT churned) AS retained_monthly
FROM churn.development;

-- name: contracts
SELECT contract, count(*) AS accounts, sum(churned::int) AS departures,
       round(100 * avg(churned::int), 4) AS churn_pct,
       sum(monthly_charges) AS monthly_billed,
       sum(monthly_charges) FILTER (WHERE churned) AS departed_monthly,
       sum(total_charges) FILTER (WHERE churned) AS departed_cumulative
FROM churn.development GROUP BY contract ORDER BY churn_pct DESC;

-- name: payments
SELECT payment_method, count(*) AS accounts, sum(churned::int) AS departures,
       round(100 * avg(churned::int), 4) AS churn_pct
FROM churn.development GROUP BY payment_method ORDER BY churn_pct DESC;

-- name: tenure
WITH bands AS (
    SELECT CASE WHEN tenure <= 12 THEN '01 | 0-12'
                WHEN tenure <= 24 THEN '02 | 13-24'
                WHEN tenure <= 48 THEN '03 | 25-48'
                ELSE '04 | 49+' END AS band, churned
    FROM churn.development
)
SELECT band, count(*) AS accounts, sum(churned::int) AS departures,
       round(100 * avg(churned::int), 4) AS churn_pct,
       round(100 * avg((NOT churned)::int), 4) AS retention_pct
FROM bands GROUP BY band ORDER BY band;

-- name: high_value
-- Empirical 90th percentile, ties included. Return aggregates only.
WITH premium AS (
    SELECT contract, monthly_charges, churned
    FROM churn.development
    WHERE monthly_charges >= (
        SELECT percentile_disc(0.9) WITHIN GROUP (ORDER BY monthly_charges)
        FROM churn.development
    )
)
SELECT contract, count(*) AS accounts, min(monthly_charges) AS group_min,
       sum(churned::int) AS departures, sum(monthly_charges) AS monthly_billed,
       sum(monthly_charges) FILTER (WHERE churned) AS departed_monthly,
       dense_rank() OVER (ORDER BY sum(monthly_charges) DESC) AS billing_rank
FROM premium GROUP BY contract ORDER BY billing_rank;

-- name: services
-- Exclude customers without internet from add-on denominators.
SELECT s.service, count(*) AS eligible,
       count(*) FILTER (WHERE s.status = 'Yes') AS subscribed,
       round(100 * avg((s.status = 'Yes')::int), 4) AS adoption_pct
FROM churn.development AS c
CROSS JOIN LATERAL (VALUES ('Security', online_security), ('Backup', online_backup),
    ('Protection', device_protection), ('Support', tech_support),
    ('TV', streaming_tv), ('Movies', streaming_movies)) AS s(service, status)
WHERE c.internet_service <> 'No'
GROUP BY s.service ORDER BY adoption_pct DESC;

-- name: retention
-- Only display segments with at least 100 accounts.
SELECT contract, internet_service, count(*) AS accounts,
       count(*) FILTER (WHERE NOT churned) AS retained,
       round(100 * avg((NOT churned)::int), 4) AS retention_pct
FROM churn.development GROUP BY contract, internet_service
HAVING count(*) >= 100 ORDER BY retention_pct DESC;

