CREATE TABLE shiosai.market.orders_stream (
  event_id STRING NOT NULL, type STRING NOT NULL,
  order_id BIGINT NOT NULL, user_id BIGINT NOT NULL,
  listing_id BIGINT NOT NULL, seller_id BIGINT NOT NULL,
  quantity INT NOT NULL, item_amount BIGINT NOT NULL,
  shipping_fee BIGINT NOT NULL, tax BIGINT NOT NULL,
  total_amount BIGINT NOT NULL, event_time TIMESTAMP NOT NULL,
  kafka_partition INT NOT NULL, kafka_offset BIGINT NOT NULL,
  kafka_time TIMESTAMP NOT NULL
) USING iceberg PARTITIONED BY (days(event_time));
