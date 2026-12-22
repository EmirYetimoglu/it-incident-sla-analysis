-- IT Incident SLA Analysis
-- Database: tickets.db (SQLite)
-- Tables:
--   events    : raw event log, one row per update of an incident (141,712 rows)
--   incidents : final state of each incident, one row per incident (24,918 rows)
--
-- made_sla starts as 1 for every incident and flips to 0 once the SLA deadline
-- is missed (it never flips back), so the value in `incidents` tells whether
-- the incident met its SLA. AVG(made_sla) therefore gives the SLA hit rate.


-- Q1. Overall volume and SLA hit rate
SELECT
    COUNT(*)                          AS incidents,
    SUM(made_sla)                     AS met_sla,
    ROUND(100.0 * AVG(made_sla), 1)   AS sla_rate_pct
FROM incidents;


-- Q2. SLA hit rate by priority
SELECT
    priority,
    COUNT(*)                          AS incidents,
    ROUND(100.0 * AVG(made_sla), 1)   AS sla_rate_pct
FROM incidents
GROUP BY priority
ORDER BY priority;


-- Q3. Worst assignment groups (min. 100 incidents), ranked by SLA hit rate
SELECT
    assignment_group,
    COUNT(*)                          AS incidents,
    ROUND(100.0 * AVG(made_sla), 1)   AS sla_rate_pct,
    COUNT(*) - SUM(made_sla)          AS missed_sla
FROM incidents
WHERE assignment_group IS NOT NULL
GROUP BY assignment_group
HAVING COUNT(*) >= 100
ORDER BY sla_rate_pct ASC
LIMIT 10;


-- Q3b. Groups that cause the most missed SLAs in absolute numbers
--      (a low rate on a small group matters less than a medium rate on a big one)
SELECT
    assignment_group,
    COUNT(*)                          AS incidents,
    COUNT(*) - SUM(made_sla)          AS missed_sla,
    ROUND(100.0 * (COUNT(*) - SUM(made_sla))
          / (SELECT COUNT(*) - SUM(made_sla) FROM incidents), 1) AS share_of_all_misses_pct
FROM incidents
WHERE assignment_group IS NOT NULL
GROUP BY assignment_group
ORDER BY missed_sla DESC
LIMIT 10;


-- Q4. Does reassignment hurt SLA?
SELECT
    CASE
        WHEN reassignment_count = 0 THEN '0'
        WHEN reassignment_count = 1 THEN '1'
        WHEN reassignment_count = 2 THEN '2'
        ELSE '3+'
    END                               AS reassignments,
    COUNT(*)                          AS incidents,
    ROUND(100.0 * AVG(made_sla), 1)   AS sla_rate_pct
FROM incidents
GROUP BY reassignments
ORDER BY reassignments;


-- Q5. Resolution time (hours) by priority: average and median
--     Incidents without a resolved_at timestamp are excluded.
--     The average is pulled up by a few very long incidents, so the median
--     (middle value) is the better "typical" number. SQLite has no MEDIAN(),
--     so it is calculated with window functions.
WITH r AS (
    SELECT
        priority,
        (julianday(resolved_at) - julianday(opened_at)) * 24          AS hours,
        ROW_NUMBER() OVER (PARTITION BY priority
                           ORDER BY julianday(resolved_at) - julianday(opened_at)) AS rn,
        COUNT(*)     OVER (PARTITION BY priority)                      AS n
    FROM incidents
    WHERE resolved_at IS NOT NULL
      AND opened_at   IS NOT NULL
)
SELECT
    priority,
    MAX(n)                                                    AS resolved_incidents,
    ROUND((SELECT AVG(hours) FROM r r2 WHERE r2.priority = r.priority), 1) AS avg_hours,
    ROUND(AVG(hours), 1)                                      AS median_hours
FROM r
WHERE rn IN ((n + 1) / 2, (n + 2) / 2)
GROUP BY priority
ORDER BY priority;


-- Q5b. Reassignment effect within Moderate priority only
--      (94% of incidents are Moderate, so this rules out priority as the explanation)
SELECT
    CASE
        WHEN reassignment_count = 0 THEN '0'
        WHEN reassignment_count = 1 THEN '1'
        WHEN reassignment_count = 2 THEN '2'
        ELSE '3+'
    END                               AS reassignments,
    COUNT(*)                          AS incidents,
    ROUND(100.0 * AVG(made_sla), 1)   AS sla_rate_pct
FROM incidents
WHERE priority = '3 - Moderate'
GROUP BY reassignments
ORDER BY reassignments;


-- Q6. Reopened vs. not reopened
SELECT
    CASE WHEN reopen_count > 0 THEN 'reopened' ELSE 'not reopened' END AS reopened,
    COUNT(*)                          AS incidents,
    ROUND(100.0 * AVG(made_sla), 1)   AS sla_rate_pct
FROM incidents
GROUP BY reopened;


-- Q7. Categories that cause the most missed SLAs
SELECT
    category,
    COUNT(*)                          AS incidents,
    COUNT(*) - SUM(made_sla)          AS missed_sla,
    ROUND(100.0 * AVG(made_sla), 1)   AS sla_rate_pct
FROM incidents
WHERE category IS NOT NULL
GROUP BY category
ORDER BY missed_sla DESC
LIMIT 10;


-- Q8. Monthly trend of incident volume and SLA hit rate
SELECT
    substr(opened_at, 1, 7)           AS month,
    COUNT(*)                          AS incidents,
    ROUND(100.0 * AVG(made_sla), 1)   AS sla_rate_pct
FROM incidents
WHERE opened_at IS NOT NULL
GROUP BY month
ORDER BY month;
