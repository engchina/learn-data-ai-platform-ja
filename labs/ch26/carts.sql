-- 第26章：放棄されたかごの書き先
CREATE TEMPORARY TABLE carts_abandoned (
  event_id STRING, user_id BIGINT, listing_id BIGINT, cart_time STRING
) WITH (
  'connector' = 'kafka',
  'topic' = 'carts-abandoned',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'format' = 'json'
);
