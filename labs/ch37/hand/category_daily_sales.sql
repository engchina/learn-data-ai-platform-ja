-- 分析：分類ごと、日ごとの商品の売上
SET spark.sql.sources.partitionOverwriteMode=dynamic;
CREATE TABLE IF NOT EXISTS mart.category_daily_sales
  (day date, category string, item_sales bigint)
  USING iceberg PARTITIONED BY (day);
INSERT OVERWRITE mart.category_daily_sales
SELECT o.day, l.category, sum(o.item_amount)
FROM market.orders o JOIN market.listings l USING (listing_id)
WHERE o.status != 'cancelled'
  AND o.day BETWEEN '2026-11-01' AND '2026-11-30'
GROUP BY o.day, l.category;
