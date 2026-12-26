"""第10章：3 か月分のクリックを 4 回重ね、日付を 91 日ずつ前へずらして、1 年分に見立てる

    spark-submit /labs/ch10/make_year.py
"""
import sys

from pyspark.sql import SparkSession

sys.path.insert(0, "/labs/ch09")
from tables import CLICKS  # noqa: E402

spark = SparkSession.builder.appName("make_year").getOrCreate()
spark.read.json("/shiosai/clicks", schema=CLICKS).createOrReplaceTempView("c")
year = spark.sql("""
    SELECT concat(event_id, '-', k) AS event_id, type, user_id, listing_id, device,
           event_time - make_interval(0, 0, 0, 91 * k) AS event_time, arrived_at - make_interval(0, 0, 0, 91 * k) AS arrived_at
    FROM c LATERAL VIEW explode(sequence(0, 3)) AS k
""")
year.write.mode("overwrite").json("/shiosai/marts/clicks_year_json")
year.write.mode("overwrite").parquet("/shiosai/marts/clicks_year")
