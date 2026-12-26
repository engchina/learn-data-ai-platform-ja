-- 第28章：注文のイベントを、Iceberg の表 orders_stream に書く
CREATE TEMPORARY TABLE orders_events (
  event_id STRING NOT NULL, type STRING NOT NULL, order_id BIGINT NOT NULL, user_id BIGINT NOT NULL,
  listing_id BIGINT NOT NULL, seller_id BIGINT NOT NULL, quantity INT NOT NULL, item_amount BIGINT NOT NULL,
  shipping_fee BIGINT NOT NULL, tax BIGINT NOT NULL, total_amount BIGINT NOT NULL, event_time TIMESTAMP(3) NOT NULL,
  -- どこから読んだか。欠けと重なりを確かめるために残す
  kafka_partition INT NOT NULL METADATA FROM 'partition' VIRTUAL,
  kafka_offset BIGINT NOT NULL METADATA FROM 'offset' VIRTUAL,
  kafka_time TIMESTAMP(3) NOT NULL METADATA FROM 'timestamp' VIRTUAL
) WITH (
  'connector' = 'kafka',
  'topic' = 'orders-events',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.group.id' = 'flink-orders-stream',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'scan.startup.mode' = 'earliest-offset',
  'format' = 'avro-confluent',
  'avro-confluent.url' = 'http://registry.kafka:8081',
  'avro-confluent.schema' = '@SCHEMA@'
);
SET 'pipeline.name' = 'orders-stream';
INSERT INTO shiosai.market.@TABLE@ SELECT * FROM orders_events;
