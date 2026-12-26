-- 経理：日ごとの売上。動かす前に、日付を書き換えること
CREATE TABLE IF NOT EXISTS mart.keiri_sales_by_day
  (sales_date date, sales bigint)
  USING iceberg PARTITIONED BY (sales_date);
INSERT INTO mart.keiri_sales_by_day
SELECT o.day AS sales_date, sum(o.total_amount) AS sales
FROM market.orders o
WHERE o.day >= '2026-11-01' AND o.day < '2026-12-01'
GROUP BY o.day;
