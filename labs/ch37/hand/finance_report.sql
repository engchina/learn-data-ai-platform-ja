-- 経理：月ごとの流通総額
CREATE OR REPLACE TABLE mart.finance_report
  USING iceberg PARTITIONED BY (month) AS
SELECT CAST(date_trunc('month', day) AS date) AS month,
  sum(gmv) AS gmv
FROM mart.daily_gmv GROUP BY 1;
