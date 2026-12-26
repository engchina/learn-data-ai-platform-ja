"""第18章：毎晩のバッチ。一日分の注文の CSV を、指定した表へ書く。何度動かしても同じ結果になる

    load.py <書く先 old|new|both> <日>…
    load.py old --all            古い表を最初から作る（演習の準備）
"""
import sys

from pyspark.sql.functions import col, lit, to_date

from lake import COLUMNS, CSV, NEW, OLD, session

target, days = sys.argv[1], sys.argv[2:]
spark = session()


def read(paths):
    return spark.read.csv(paths, header=True, schema=COLUMNS).withColumn("day", to_date(col("ordered_at")))


def write(rows, name):
    if name == "old":
        rows.write.mode("overwrite").partitionBy("day").parquet(OLD)
    else:
        rows.sortWithinPartitions("day").writeTo(NEW).overwritePartitions()


targets = ["old", "new"] if target == "both" else [target]
if days == ["--all"]:
    write(read(CSV).where(col("day") < lit("2026-11-28")).repartition("day"), "old")
    print("古い表を作りました")
for day in [d for d in days if d != "--all"]:
    rows = read(f"{CSV}/{day}.csv").coalesce(1).cache()
    for name in targets:
        write(rows, name)
    print(f"{day}：{rows.count():,} 行を書きました（{'、'.join(targets)}）")
