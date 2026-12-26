"""第40章：一日分の CSV を枝に書き、検査し、合格したら公開する（load.sh が、Spark の Pod の中で動かす）"""
import json
import sys
from pathlib import Path

from audit import Gate
from lake import session
from pyspark.sql.functions import col, to_date

source = json.loads(Path("source.json").read_text())
table, spark = "shiosai." + source["table"], session()
gate = Gate(spark, "orders")

types = ", ".join(f"{c} {t}" for c, t in source["columns"].items() if c != "day")
rows = (spark.read.csv(Path("day.csv").resolve().as_uri(), header=True, schema=types)
        .withColumn("day", to_date("ordered_at")).coalesce(1).cache())
days = [r[0] for r in rows.select("day").distinct().collect()]
if len(days) != 1 or days[0] is None:
    sys.exit(f"一日分のファイルではありません：{days}")

gate.open(table)
rows.writeTo(table).overwrite(col("day") == days[0])                 # 枝に入る
found = gate.failures(spark.table(table).where(col("day") == days[0]),
                      source["checks"], source["unique"])
print(f"{days[0]} の {rows.count():,} 行を、枝 {gate.branch} に書きました")
for name, count in found.items():
    print(f"{'NG' if count else 'OK'}  {name}：満たさない行 {count:,}")
if any(found.values()):
    print("公開しません。枝は、調べるために残します")
    sys.exit(1)
gate.publish(table)
print("合格したので、公開しました")
