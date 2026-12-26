"""第9章：日とカテゴリーごとの売上（商品の金額、取消しを除く）を作る

    spark-submit /labs/ch09/daily_sales.py
"""
from pyspark.sql import SparkSession

from tables import open_tables

spark = SparkSession.builder.appName("daily_sales").getOrCreate()
open_tables(spark)
sales = spark.sql("""
    SELECT to_date(o.ordered_at) AS day, l.category, count(*) AS orders, sum(o.item_amount) AS item_sales
    FROM orders o JOIN listings l ON o.listing_id = l.listing_id
    WHERE o.status <> 'cancelled'
    GROUP BY to_date(o.ordered_at), l.category
""")
sales.write.mode("overwrite").parquet("/shiosai/marts/category_daily_sales")

saved = spark.read.parquet("/shiosai/marts/category_daily_sales")
saved.orderBy("day", saved.item_sales.desc()).show(5)
rows, total = saved.selectExpr("count(*)", "sum(item_sales)").first()
print(f"行数 {rows:,}  売上の合計 {total:,} 円")
