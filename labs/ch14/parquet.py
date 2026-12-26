"""第14章：ただの Parquet の置き場所で、列の名前を変えるとどうなるかを見る"""
from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("parquet-rename").getOrCreate()
path = "/shiosai/lake/try-parquet"
orders = spark.table("lake.market.orders").select("order_id", "tax_amount").orderBy("order_id")
old = orders.limit(2).withColumnRenamed("tax_amount", "tax")
new = orders.where("order_id IN (3, 4)")
old.write.mode("overwrite").parquet(path)        # 名前を変える前に書いた分
new.write.mode("append").parquet(path)           # 変えた後に書いた分
spark.read.option("mergeSchema", True).parquet(path).orderBy("order_id").show()
