-- 第49章：注文を読み、直近の流通総額を書く。ヘッダーも、列として読み書きする
CREATE TEMPORARY TABLE orders_live (
  order_id BIGINT, amount BIGINT, ordered_at DOUBLE,
  headers MAP<STRING, BYTES> METADATA
) WITH (
  'connector' = 'kafka',
  'topic' = 'orders-live',
  'properties.group.id' = 'flink-gmv-live',
  'scan.startup.mode' = 'earliest-offset',
  'format' = 'json',
  @KAFKA@
);
CREATE TEMPORARY TABLE gmv_live (
  order_id BIGINT, gmv BIGINT, orders BIGINT, ordered_at DOUBLE,
  headers MAP<STRING, BYTES> METADATA
) WITH (
  'connector' = 'kafka',
  'topic' = 'gmv-live',
  'format' = 'json',
  'sink.delivery-guarantee' = '@GUARANTEE@',
  'sink.transactional-id-prefix' = 'flink-gmv-live',
  'properties.transaction.timeout.ms' = '600000',
  @KAFKA@
);
