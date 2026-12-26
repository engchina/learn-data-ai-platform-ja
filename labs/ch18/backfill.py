"""第18章：過去の分を、古い表から新しい表へ月ごとに写す。途中で止まっても、もう写した月は飛ばす"""
import time
from datetime import date

from lake import NEW, new, old, session
from pyspark.sql.functions import col

spark = session()
spark.sql(f"""CREATE TABLE IF NOT EXISTS {NEW} (order_id bigint, user_id bigint, listing_id bigint, seller_id bigint,
    quantity int, item_amount bigint, shipping_fee bigint, tax bigint, total_amount bigint, status string,
    ordered_at timestamp, cancelled_at timestamp, day date) USING iceberg PARTITIONED BY (day)""")


def counts(table):
    return {str(r[0]): r[1] for r in table.groupBy("day").count().collect()}


source, want, done = old(spark), counts(old(spark)), counts(new(spark))
for month in sorted({d[:7] for d in want}):
    days = sorted(d for d in want
                  if d.startswith(month) and done.get(d) != want[d])
    if not days:
        print(f"{month}：写し終わっています")
        continue
    began = time.time()
    (source.where(col("day").isin([date.fromisoformat(d) for d in days]))
     .repartition("day").sortWithinPartitions("day")
     .writeTo(NEW).overwritePartitions())      # その日の分だけを入れ替える
    print(f"{month}：{len(days)} 日、{sum(want[d] for d in days):,} 行"
          f"を写しました（{time.time() - began:.1f} 秒）", flush=True)
