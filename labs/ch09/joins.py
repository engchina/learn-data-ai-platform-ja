"""第9章：クリックと出品を三つの方法で結合し、時間と、ノードの間で送った量を比べる

    spark-submit /labs/ch09/joins.py          三つの方法を 9 周ずつ
    spark-submit /labs/ch09/joins.py clicks   大きいほうのクリックを配ってみる
"""
import statistics
import sys

from pyspark.sql import SparkSession

from measure import Measure

SQL = """
    SELECT /*+ {hint} */ l.category, c.type, count(*) AS events
    FROM clicks c JOIN listings l ON c.listing_id = l.listing_id
    GROUP BY l.category, c.type
"""
METHODS = ("BROADCAST(l)", "SHUFFLE_HASH(l)", "MERGE(l)")
ROUNDS, WARM_UP = 9, 2  # 初めの 2 周は、準備の時間が入るので捨てる

spark = SparkSession.builder.appName("joins").getOrCreate()
spark.read.parquet("/shiosai/parquet/clicks").createOrReplaceTempView("clicks")
spark.read.parquet("/shiosai/parquet/listings").createOrReplaceTempView("listings")
measure = Measure(spark)

if sys.argv[1:] == ["clicks"]:
    for n in range(1, 6):
        try:
            r = measure.run("clicks", spark.sql(SQL.format(hint="BROADCAST(c)")).collect)
            print(f"{n} 回目：{r['seconds']:.1f} 秒  配った表 {r['broadcast'][0]}")
        except Exception as e:
            print(f"{n} 回目：失敗  " + str(e).split("SparkException: ")[-1].split(". As a workaround")[0])
            break
    sys.exit()

answers, results = set(), {hint: [] for hint in METHODS}
for _ in range(ROUNDS):
    for hint in METHODS:
        query = spark.sql(SQL.format(hint=hint))
        results[hint].append(measure.run(hint, lambda: answers.add(tuple(sorted(tuple(r) for r in query.collect())))))

print("時間の中央値（最小〜最大）  シャッフル   配った表  方法")
for hint in METHODS:
    seconds = [r["seconds"] for r in results[hint][WARM_UP:]]
    last = results[hint][-1]
    print(f"{statistics.median(seconds):>8.2f} 秒（{min(seconds):.2f}〜{max(seconds):.2f}）{last['shuffle'] / 1024 ** 2:>10.1f} MB"
          f"  {(last['broadcast'] or ['-'])[0]:>9}   {hint}")
print("三つの結果は", "同じ" if len(answers) == 1 else "違う")
