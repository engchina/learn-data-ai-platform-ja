-- 第30章：同じトピックを、三つの表へ、別々のジョブで書く
CREATE TEMPORARY TABLE changes (
  order_id BIGINT, type STRING, seller_id BIGINT, total_amount BIGINT, event_time TIMESTAMP(3),
  kafka_time TIMESTAMP(3) METADATA FROM 'timestamp' VIRTUAL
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
SET 'pipeline.name' = 'to-iceberg';
INSERT INTO shiosai.market.orders_now /*+ OPTIONS('write.distribution-mode' = 'hash') */ SELECT * FROM changes;
SET 'pipeline.name' = 'to-paimon';
INSERT INTO paimon.market.orders_now SELECT * FROM changes;
SET 'pipeline.name' = 'to-fluss';
INSERT INTO fluss.market.orders_now_fluss SELECT * FROM changes;
