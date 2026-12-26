-- 第26章：クリックの表。トピックの名前と待つ時間（時:分:秒）は、run.sh が入れる
CREATE TEMPORARY TABLE clicks (
  event_id STRING, type STRING, user_id BIGINT, listing_id BIGINT,
  event_time TIMESTAMP(3), arrived_at TIMESTAMP(3),
  late_ms AS TIMESTAMPDIFF(SECOND, event_time, arrived_at) * 1000,
  WATERMARK FOR event_time AS event_time - INTERVAL '@DELAY@' HOUR TO SECOND
) WITH (
  'connector' = 'kafka',
  'topic' = '@TOPIC@',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.group.id' = 'flink-ch26',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'scan.startup.mode' = 'earliest-offset',
  -- 1 件読むたびに、ウォーターマークを進める。既定は 0.2 秒ごとなので、ためた分を速く読むと、進み方が粗くなる
  'scan.watermark.emit.strategy' = 'on-event',
  'scan.bounded.mode' = 'latest-offset',
  'format' = 'json'
);
