-- 第30章：Fluss の表を、1 分ごとに Iceberg へ移すようにする
ALTER TABLE fluss.market.orders_now_fluss SET (
  'table.datalake.enabled' = 'true', 'table.datalake.freshness' = '1min');
