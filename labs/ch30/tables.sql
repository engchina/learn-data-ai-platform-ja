-- 第30章：注文ごとの、いまの状態。同じ列の表を、三つの方式で作る

CREATE TABLE shiosai.market.orders_now (
  order_id BIGINT NOT NULL, type STRING, seller_id BIGINT, total_amount BIGINT,
  event_time TIMESTAMP(6), kafka_time TIMESTAMP(6),
  PRIMARY KEY (order_id) NOT ENFORCED
) WITH ('format-version' = '2', 'write.upsert.enabled' = 'true');

CREATE DATABASE IF NOT EXISTS paimon.market;
CREATE TABLE paimon.market.orders_now (
  order_id BIGINT NOT NULL, type STRING, seller_id BIGINT, total_amount BIGINT,
  event_time TIMESTAMP(6), kafka_time TIMESTAMP(6),
  PRIMARY KEY (order_id) NOT ENFORCED
) WITH ('bucket' = '4', 'sequence.field' = 'event_time');

CREATE DATABASE IF NOT EXISTS fluss.market;
CREATE TABLE fluss.market.orders_now_fluss (
  order_id BIGINT NOT NULL, type STRING, seller_id BIGINT, total_amount BIGINT,
  event_time TIMESTAMP(6), kafka_time TIMESTAMP(6),
  PRIMARY KEY (order_id) NOT ENFORCED
) WITH ('bucket.num' = '4',
  'table.merge-engine' = 'versioned',
  'table.merge-engine.versioned.ver-column' = 'event_time');
