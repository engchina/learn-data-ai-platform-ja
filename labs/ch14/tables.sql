-- 第14章：いまの版が使うファイルを、種類ごとに数える（0 データ、1 削除ファイル）
SELECT content, count(*) AS files, sum(record_count) AS rows,
  round(sum(file_size_in_bytes) / 1024 / 1024, 1) AS mb
FROM lake.market.orders.files GROUP BY content ORDER BY content;
