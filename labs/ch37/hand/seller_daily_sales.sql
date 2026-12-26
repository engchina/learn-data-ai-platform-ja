-- 分析：出品者ごと、日ごとの商品の売上
CREATE TABLE IF NOT EXISTS mart.seller_daily_sales
  (day date, seller_id bigint, item_sales bigint)
  USING iceberg PARTITIONED BY (day);
DELETE FROM mart.seller_daily_sales
WHERE day BETWEEN '2026-11-01' AND '2026-11-30';
INSERT INTO mart.seller_daily_sales
SELECT day, seller_id, sum(item_amount) FROM market.orders
WHERE day BETWEEN '2026-11-01' AND '2026-11-30'
  AND status <> 'cancelled'
GROUP BY day, seller_id;
