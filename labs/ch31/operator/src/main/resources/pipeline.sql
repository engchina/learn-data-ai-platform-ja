CREATE TEMPORARY TABLE input (@IN_COLUMNS@) WITH (
  'connector' = 'kafka',
  'topic' = '@IN_TOPIC@',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.group.id' = 'flink-@NAME@',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'scan.startup.mode' = 'earliest-offset',
  'format' = 'json'
);
CREATE TEMPORARY TABLE output (@OUT_COLUMNS@, PRIMARY KEY (@KEY@) NOT ENFORCED) WITH (
  'connector' = 'upsert-kafka',
  'topic' = '@OUT_TOPIC@',
  'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider',
  'sink.buffer-flush.max-rows' = '1000',
  'sink.buffer-flush.interval' = '1s',
  'key.format' = 'json',
  'value.format' = 'json'
);
SET 'pipeline.name' = '@NAME@';
INSERT INTO output
@QUERY@;
