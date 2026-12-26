"""日次の流通総額を、分類ごとに集計する

    daily_gmv.py <日>

流通総額は、取り消されていない注文の total_amount（商品、送料、税の合計）と決める。
"""
import sys

from pyspark.sql.functions import col, count, lit, sum as total

from lake import result, session

day = sys.argv[1]
TABLE = "shiosai.mart.daily_gmv"
spark = session()
spark.sql("CREATE NAMESPACE IF NOT EXISTS shiosai.mart")
spark.sql(f"""CREATE TABLE IF NOT EXISTS {TABLE}
  (day date, category string, orders bigint, gmv bigint)
  USING iceberg PARTITIONED BY (day)
  TBLPROPERTIES ('commit.retry.num-retries' = '20')""")

orders = (spark.table("shiosai.market.orders")
          .where((col("day") == lit(day).cast("date"))
                 & (col("status") != "cancelled")))
source = orders.agg(count("*"), total("total_amount")).first()
if source[0] == 0:                     # 空の日で上書きしない
    sys.exit(f"{day} の注文がありません")
rows = (orders.join(spark.table("shiosai.market.listings"), "listing_id")
        .groupBy("day", "category")
        .agg(count("*").alias("orders"),
             total("total_amount").alias("gmv")))
# この日の区分だけを、一度に入れ替える。何度動かしても、同じ結果になる
(rows.coalesce(1).writeTo(TABLE)
 .overwrite(col("day") == lit(day).cast("date")))

made = (spark.table(TABLE).where(col("day") == lit(day).cast("date"))
        .agg(total("orders"), total("gmv")).first())
result(day=day, orders=made[0], gmv=made[1],
       source_orders=source[0], source_gmv=source[1])
