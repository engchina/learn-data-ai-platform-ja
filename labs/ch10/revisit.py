"""第10章：クリックの一件ずつに「同じ人が、同じ出品者を、前に見てから何秒たったか」を付けた明細を作る

    spark-submit /labs/ch10/revisit.py <段階>

段階  0 受け取ったままのジョブ
      1 分け方を直す        （出品者だけでなく、出品者と利用者で分ける）
      2 まとめ方を直す      （一つのタスクに集める量の目安を、64MB から 16MB に減らす）
      3 運ぶ量を直す        （題名と説明は、並べ替えた後に付ける）
      4 読む形式を直す      （JSON をやめて、Parquet を読む）
"""
import sys

from pyspark.sql import SparkSession

sys.path.insert(0, "/labs/ch09")
from measure import Measure  # noqa: E402
from tables import CLICKS, LISTINGS  # noqa: E402

stage = int(sys.argv[1])
spark = SparkSession.builder.appName(f"revisit-{stage}").getOrCreate()
if stage >= 2:
    spark.conf.set("spark.sql.adaptive.advisoryPartitionSizeInBytes", "16m")
if stage < 4:
    clicks = spark.read.json("/shiosai/marts/clicks_year_json", schema=CLICKS)
else:
    clicks = spark.read.parquet("/shiosai/marts/clicks_year")
clicks.createOrReplaceTempView("clicks")
spark.read.csv("/shiosai/master/listings.csv", header=True, schema=LISTINGS).createOrReplaceTempView("listings")

KEYS = "seller_id" if stage < 1 else "seller_id, user_id"
ORDER = "user_id, event_time, event_id" if stage < 1 else "event_time, event_id"
WIDE = """
    SELECT *, CASE WHEN lag(user_id) OVER w = user_id
                   THEN unix_timestamp(event_time) - unix_timestamp(lag(event_time) OVER w) END AS seconds_since
    FROM (SELECT /*+ BROADCAST(l) */ c.*, l.seller_id, l.category, l.title, l.description
          FROM clicks c JOIN listings l ON c.listing_id = l.listing_id)
    WINDOW w AS (PARTITION BY {keys} ORDER BY {order})
"""
NARROW = """
    SELECT /*+ BROADCAST(l) */ n.*, l.category, l.title, l.description
    FROM (SELECT *, CASE WHEN lag(user_id) OVER w = user_id
                         THEN unix_timestamp(event_time) - unix_timestamp(lag(event_time) OVER w) END AS seconds_since
          FROM (SELECT /*+ BROADCAST(l) */ c.*, l.seller_id FROM clicks c JOIN listings l ON c.listing_id = l.listing_id)
          WINDOW w AS (PARTITION BY {keys} ORDER BY {order})) n
    JOIN listings l ON n.listing_id = l.listing_id
"""
out = f"/shiosai/marts/revisit"
query = spark.sql((WIDE if stage < 3 else NARROW).format(keys=KEYS, order=ORDER))
measure = Measure(spark)
r = measure.run(f"revisit-{stage}", lambda: query.write.mode("overwrite").parquet(out))
print(f"段階 {stage}  全体 {r['seconds']:.0f} 秒  シャッフル {r['shuffle'] / 1024 ** 2:,.0f} MB  "
      f"スピル {r['spill'] / 1024 ** 2:,.0f} MB  GC {r['gc']:.1f} 秒")
for s in sorted(r["stages"], key=lambda s: s["stageId"]):
    q = measure.get(f"/stages/{s['stageId']}/{s['attemptId']}/taskSummary?quantiles=0.5,1.0")
    ms, spill = q["duration"], q["diskBytesSpilled"]
    print(f"  ステージ {s['stageId']}  タスク {s['numTasks']:>3}  時間 中央 {ms[0] / 1000:>5.1f} 最大 {ms[1] / 1000:>5.1f} 秒  "
          f"最大のスピル {spill[1] / 1024 ** 2:>4.0f} MB")
done = spark.read.parquet(out)
print("行数 {:,}  前に見た記録がある行 {:,}  平均 {:,.0f} 秒".format(
    *done.selectExpr("count(*)", "count(seconds_since)", "avg(seconds_since)").first()))
print("記録", spark.sparkContext.applicationId)
