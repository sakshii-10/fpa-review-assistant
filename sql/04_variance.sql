GO
CREATE OR ALTER VIEW dbo.v_variance_account AS
WITH base AS (
    SELECT
        p.date_key,
        DATEFROMPARTS(p.date_key / 10000, p.date_key / 100 % 100, 1) AS month_start,
        p.account_key, a.account_name, a.account_type,
        p.actual, p.budget,
        -- LAG(12) is safe because every account has all 48 months
        LAG(p.actual, 12) OVER (PARTITION BY p.account_key ORDER BY p.date_key) AS actual_py,
        SUM(p.actual) OVER (PARTITION BY p.account_key, p.date_key / 10000
                            ORDER BY p.date_key ROWS UNBOUNDED PRECEDING) AS ytd_actual,
        SUM(p.budget) OVER (PARTITION BY p.account_key, p.date_key / 10000
                            ORDER BY p.date_key ROWS UNBOUNDED PRECEDING) AS ytd_budget
    FROM dbo.fact_pl AS p
    JOIN dbo.dim_account AS a ON a.account_key = p.account_key
)
SELECT
    date_key, month_start, account_key, account_name, account_type,
    actual, budget,
    actual - budget                                              AS variance,
    ROUND(100.0 * (actual - budget) / NULLIF(budget, 0), 1)      AS variance_pct,
    actual_py,
    actual - actual_py                                           AS variance_py,
    ROUND(100.0 * (actual - actual_py) / NULLIF(actual_py, 0), 1) AS variance_py_pct,
    ytd_actual, ytd_budget,
    ytd_actual - ytd_budget                                      AS ytd_variance,
    ROUND(100.0 * (ytd_actual - ytd_budget) / NULLIF(ytd_budget, 0), 1) AS ytd_variance_pct,
    CASE WHEN actual = budget THEN 'On budget'
         WHEN account_type = 'revenue' AND actual > budget THEN 'Favourable'
         WHEN account_type <> 'revenue' AND actual < budget THEN 'Favourable'
         ELSE 'Adverse' END                                      AS fav_adv
FROM base;
GO

CREATE OR ALTER VIEW dbo.v_pl_summary AS
WITH m AS (
    SELECT date_key, month_start,
        SUM(CASE WHEN account_name = 'Revenue' THEN actual END) AS revenue_act,
        SUM(CASE WHEN account_name = 'Revenue' THEN budget END) AS revenue_bud,
        SUM(CASE WHEN account_name = 'COGS'    THEN actual END) AS cogs_act,
        SUM(CASE WHEN account_name = 'COGS'    THEN budget END) AS cogs_bud,
        SUM(CASE WHEN account_type = 'opex'    THEN actual END) AS opex_act,
        SUM(CASE WHEN account_type = 'opex'    THEN budget END) AS opex_bud
    FROM dbo.v_variance_account
    GROUP BY date_key, month_start
)
SELECT
    date_key, month_start,
    revenue_act, revenue_bud, cogs_act, cogs_bud,
    revenue_act - cogs_act                   AS gp_act,
    revenue_bud - cogs_bud                   AS gp_bud,
    opex_act, opex_bud,
    revenue_act - cogs_act - opex_act        AS op_act,
    revenue_bud - cogs_bud - opex_bud        AS op_bud,
    ROUND(100.0 * (revenue_act - cogs_act) / NULLIF(revenue_act, 0), 1)             AS gm_pct_act,
    ROUND(100.0 * (revenue_bud - cogs_bud) / NULLIF(revenue_bud, 0), 1)             AS gm_pct_bud,
    ROUND(100.0 * (revenue_act - cogs_act - opex_act) / NULLIF(revenue_act, 0), 1)  AS op_pct_act,
    ROUND(100.0 * (revenue_bud - cogs_bud - opex_bud) / NULLIF(revenue_bud, 0), 1)  AS op_pct_bud
FROM m;
GO