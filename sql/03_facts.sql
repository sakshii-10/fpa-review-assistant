GO
CREATE OR ALTER VIEW dbo.v_fact_drivers AS
WITH base AS (
select DATEFROMPARTS(YEAR(s.order_date), MONTH(s.order_date),1) as month_start, c.category_key as cat_key,
        c.category_name as cat_name, sum(s.quantity) as volume, sum(s.sales) as revenue, sum(s.sales)/nullif(sum(s.quantity),0) as price
from stg_superstore s join map_subcategory sc on s.sub_category=sc.sub_category 
join dim_category c on sc.category_key=c.category_key
group by DATEFROMPARTS(YEAR(s.order_date), MONTH(s.order_date),1),c.category_key, c.category_name),
with_py AS (
    SELECT
        month_start, cat_key, volume, revenue, price,
        LAG(volume,  12) OVER (PARTITION BY cat_key ORDER BY month_start) AS volume_py,
        LAG(price, 12) OVER (PARTITION BY cat_key ORDER BY month_start) AS price_py,
        LAG(revenue, 12) OVER (PARTITION BY cat_key ORDER BY month_start) AS revenue_py
    FROM base
)
SELECT
    month_start, cat_key, volume, revenue, price,volume_py, revenue_py,price_py,(volume - volume_py) * price_py as volume_effect, (price - price_py) * volume as price_effect, (revenue - revenue_py) as rev_effect
FROM with_py;
GO
select * from dbo.v_fact_drivers;
