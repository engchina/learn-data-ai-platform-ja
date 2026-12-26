-- 第26章：1 分ごとのウィンドウで数える。ウィンドウを閉じた後に届いたものは、数えない
CREATE TEMPORARY TABLE clicks_windows (
  window_start TIMESTAMP(3), clicks BIGINT
) WITH (
  'connector' = 'kafka',
  'topic' = 'clicks-windows',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'format' = 'json'
);

INSERT INTO clicks_windows
SELECT window_start, COUNT(*)
FROM TUMBLE(DATA => TABLE clicks, TIMECOL => DESCRIPTOR(event_time), SIZE => INTERVAL '1' MINUTE)
GROUP BY window_start, window_end;
