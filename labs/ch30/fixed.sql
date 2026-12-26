-- 第30章：Flink の側で、注文ごとに、いちばん新しい時刻の行だけを選んでから、Iceberg に書く
CREATE TABLE shiosai.market.orders_now_fixed (
  order_id BIGINT NOT NULL, type STRING, seller_id BIGINT, total_amount BIGINT,
  event_time TIMESTAMP(6), kafka_time TIMESTAMP(6),
  PRIMARY KEY (order_id) NOT ENFORCED
) WITH ('format-version' = '2', 'write.upsert.enabled' = 'true');
CREATE TEMPORARY TABLE changes (
  order_id BIGINT, type STRING, seller_id BIGINT, total_amount BIGINT, event_time TIMESTAMP(3),
  kafka_time TIMESTAMP(3) METADATA FROM 'timestamp' VIRTUAL,
  kafka_offset BIGINT METADATA FROM 'offset' VIRTUAL
) WITH (
  'connector' = 'kafka',
  'topic' = 'sales-orders',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'scan.startup.mode' = 'earliest-offset',
  'format' = 'json'
);
SET 'execution.checkpointing.interval' = '10s';
SET 'parallelism.default' = '2';
SET 'pipeline.name' = 'to-iceberg-fixed';
INSERT INTO shiosai.market.orders_now_fixed
SELECT order_id, type, seller_id, total_amount, event_time, kafka_time
FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id
        ORDER BY event_time DESC, kafka_offset DESC) AS n FROM changes)
WHERE n = 1;
