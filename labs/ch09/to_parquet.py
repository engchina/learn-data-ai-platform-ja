"""第9章：クリックと出品を、列ごとに並べる形式（Parquet）で書き直す

    spark-submit /labs/ch09/to_parquet.py
"""
from pyspark.sql import SparkSession

from tables import open_tables

spark = SparkSession.builder.appName("to_parquet").getOrCreate()
open_tables(spark)
spark.table("clicks_json").write.mode("overwrite").parquet("/shiosai/parquet/clicks")
spark.table("listings").coalesce(1).write.mode("overwrite").parquet("/shiosai/parquet/listings")
