-- 営業：日ごとの注文の金額
CREATE TABLE IF NOT EXISTS mart.daily_sales (day date, amount bigint)
  USING iceberg PARTITIONED BY (day);
INSERT OVERWRITE mart.daily_sales
SELECT day, sum(total_amount) FROM market.orders
WHERE day BETWEEN '2026-11-01' AND '2026-11-30'
GROUP BY day;
