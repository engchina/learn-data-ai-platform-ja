"""第13章：二つの書き手が、同じ版から始めて同時に書く。組合せごとに、どちらが通るかを表示する"""
import threading

from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("race").getOrCreate()
T = "lake.market.orders_race"


def fresh(isolation="serializable"):
    spark.sql(f"DROP TABLE IF EXISTS {T} PURGE")
    spark.sql(f"""CREATE TABLE {T} USING iceberg PARTITIONED BY (days(ordered_at))
        TBLPROPERTIES ('write.update.isolation-level' = '{isolation}')
        AS SELECT * FROM lake.market.orders WHERE ordered_at < '2026-09-03'""")


def update(day):
    return f"UPDATE {T} SET quantity = quantity + 1 WHERE ordered_at >= '{day}' AND ordered_at < date_add('{day}', 1)"


def insert(day):
    return f"INSERT INTO {T} SELECT * FROM lake.market.orders WHERE ordered_at >= '{day}' AND ordered_at < date_add('{day}', 1) LIMIT 10"


def race(title, *statements, isolation="serializable"):
    fresh(isolation)
    results, gate = {}, threading.Barrier(len(statements))

    def write(n, sql):
        gate.wait()
        try:
            spark.sql(sql)
            results[n] = "成功"
        except Exception as error:
            kind, _, reason = next(s for s in str(error).split("\n") if "Exception: " in s).partition("Exception: ")
            results[n] = f"失敗 {kind.split('.')[-1]}Exception: {reason[:33]}…"

    threads = [threading.Thread(target=write, args=x) for x in enumerate(statements)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    versions = spark.sql(f"SELECT count(*) FROM {T}.snapshots").first()[0]
    print(f"{title}\n  A {results[0]}\n  B {results[1]}\n  スナップショット {versions}", flush=True)


race("1. 二つとも追加", insert("2026-09-01"), insert("2026-09-01"))
race("2. 別の日を更新", update("2026-09-01"), update("2026-09-02"))
race("3. 同じ日を更新", update("2026-09-01"), update("2026-09-01"))
race("4. 同じ日を、更新と追加", update("2026-09-01"), insert("2026-09-01"))
race("5. 4 と同じ。更新の分離レベルは snapshot", update("2026-09-01"), insert("2026-09-01"), isolation="snapshot")
spark.sql(f"DROP TABLE {T} PURGE")
