-- 第25章：クリックを、起きた時刻の 1 分ごとに数える。クリックの数と、した人の数
SET 'pipeline.name' = 'clicks-per-minute';

CREATE TEMPORARY TABLE clicks (
  event_id STRING, type STRING, user_id BIGINT, listing_id BIGINT,
  event_time TIMESTAMP(3)
) WITH (
  'connector' = 'kafka',
  'topic' = 'clicks',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.group.id' = 'flink-clicks-per-minute',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'scan.startup.mode' = 'earliest-offset',
  'format' = 'json'
);

CREATE TEMPORARY TABLE clicks_per_minute (
  `minute` STRING, clicks BIGINT, users BIGINT,
  PRIMARY KEY (`minute`) NOT ENFORCED
) WITH (
  'connector' = 'upsert-kafka',
  'topic' = 'clicks-per-minute',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'key.format' = 'json',
  'value.format' = 'json'
);

INSERT INTO clicks_per_minute
SELECT DATE_FORMAT(event_time, 'yyyy-MM-dd HH:mm'),
       COUNT(*), COUNT(DISTINCT user_id)
FROM clicks
GROUP BY DATE_FORMAT(event_time, 'yyyy-MM-dd HH:mm');
