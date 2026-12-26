"""第14章：列 channel（注文の入口）を、20 回に分けて埋める。更新のしかたは merge-on-read"""
import time

from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("backfill").getOrCreate()
spark.sql("ALTER TABLE lake.market.orders SET TBLPROPERTIES ('write.update.mode' = 'merge-on-read')")
began = time.time()
for k in range(20):
    spark.sql(f"""UPDATE lake.market.orders
        SET channel = CASE WHEN user_id % 3 = 0 THEN 'web' ELSE 'app' END
        WHERE order_id % 20 = {k}""")
print(f"20 回の更新 {time.time() - began:.0f} 秒")
spark.table("lake.market.orders").groupBy("channel").count().orderBy("channel").show()
