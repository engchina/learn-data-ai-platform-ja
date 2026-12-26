-- 第13章：HDFS の CSV から、注文の表 orders を作る
CREATE NAMESPACE IF NOT EXISTS lake.market;

CREATE TEMPORARY VIEW orders_csv (
  order_id BIGINT, user_id BIGINT, listing_id BIGINT, seller_id BIGINT,
  quantity INT, item_amount BIGINT, shipping_fee BIGINT, tax BIGINT,
  total_amount BIGINT, status STRING,
  ordered_at TIMESTAMP_NTZ, cancelled_at TIMESTAMP_NTZ
) USING csv OPTIONS (path '/shiosai/orders', header 'true');

CREATE TABLE lake.market.orders
USING iceberg
PARTITIONED BY (days(ordered_at))
AS SELECT * FROM orders_csv;

SELECT count(*) AS orders, sum(total_amount) AS total
FROM lake.market.orders;
