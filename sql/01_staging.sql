select * from stg_superstore;

select DATEFROMPARTS(YEAR(order_date), MONTH(order_date), 1) as month_start_date, count(*) as total_rows, sum(quantity) as total_quantity, sum(sales) as total_sales
from stg_superstore
group by DATEFROMPARTS(YEAR(order_date), MONTH(order_date), 1)
order by month_start_date;

WITH monthly AS (
    select DATEFROMPARTS(YEAR(order_date), MONTH(order_date), 1) as month_start_date, count(*) as total_rows, sum(quantity) as total_quantity, sum(sales) as total_sales
from stg_superstore
group by DATEFROMPARTS(YEAR(order_date), MONTH(order_date), 1)
)
SELECT min(month_start_date) as min_r, max(month_start_date) as max_r,  count(*) as total_count, DATEDIFF(MONTH, min(month_start_date), max(month_start_date)) + 1 as count_check
FROM monthly;

select count(*) as bad_data
from stg_superstore
where (quantity IS NULL OR quantity<=0) OR sales IS NULL;

SELECT order_date, sales, quantity, sales / NULLIF(quantity, 0) AS price
FROM stg_superstore;