"""第9章：第1節の集計の実行計画を、動かした後に表示する

    spark-submit /labs/ch09/plan.py
"""
from pyspark.sql import SparkSession

from tables import open_tables

spark = SparkSession.builder.appName("plan").getOrCreate()
open_tables(spark)
sales = spark.sql("""
    SELECT to_date(o.ordered_at) AS day, l.category, count(*) AS orders, sum(o.item_amount) AS item_sales
    FROM orders o JOIN listings l ON o.listing_id = l.listing_id
    WHERE o.status <> 'cancelled'
    GROUP BY to_date(o.ordered_at), l.category
""")
sales.collect()
sales.explain("formatted")
