"""仕様から作った計画のとおりに、データセットを作り直す（第37章）

    dataset.py <データセット> <日>            その日の区分。月の表なら、その日を含む月
    dataset.py <データセット> <始め/終わり>   その期間の区分
    dataset.py <データセット,…> <期間>        並べた順に、一つの Spark で続けて作る（第38章）
"""
import json
import sys
import time
import urllib.request
from calendar import monthrange
from datetime import date
from pathlib import Path

from pyspark.sql.functions import col, lit

from audit import Gate
from lake import result, session


def span(period, monthly):
    """期間の始めと終わり。月の表は、月の全体を作り直す"""
    first, last = (date.fromisoformat(d) for d in (period.split("/") * 2)[:2])
    if monthly:
        return first.replace(day=1), last.replace(day=monthrange(last.year, last.month)[1])
    return first, last


def scans(plan):
    """実行した計画の中で、表を読む所を集める。包みは、開いてから進む"""
    kind = plan.getClass().getSimpleName()
    if kind == "AdaptiveSparkPlanExec":
        return scans(plan.executedPlan())
    if kind == "InMemoryTableScanExec":
        return scans(plan.relation().cachedPlan())
    if kind.endswith("QueryStageExec"):
        return scans(plan.plan())
    children = [plan.children().apply(i) for i in range(plan.children().size())]
    return [s for c in children for s in scans(c)] if children else [plan]


def task_ms():
    """計算する係が働いた時間の、ここまでの合計（ドライバーの画面と同じ REST API から）"""
    spark.sparkContext._jsc.sc().listenerBus().waitUntilEmpty()
    url = f"http://localhost:4040/api/v1/applications/{spark.sparkContext.applicationId}/stages"
    return sum(s["executorRunTime"] for s in json.loads(urllib.request.urlopen(url).read()))


names, period = sys.argv[1:]
plans = json.loads(Path(__file__).with_name("datasets.json").read_text())
spark = session()
report = {}
# 計画に検査があれば、枝に書いておき、すべてが合格したら公開する（第40章）
audited = {n: plans[n] for n in names.split(",") if "checks" in plans[n]}
gate = Gate(spark, names.split(",")[0])
for plan in audited.values():
    spark.sql(f"CREATE NAMESPACE IF NOT EXISTS shiosai.{plan['table'].rsplit('.', 1)[0]}")
    spark.sql(plan["create"])
    gate.open("shiosai." + plan["table"])
for name in names.split(","):
    plan, began, worked = plans[name], time.time(), task_ms()
    table, by = "shiosai." + plan["table"], plan["partition"]
    first, last = span(period, plan["monthly"])
    spark.sql(f"CREATE NAMESPACE IF NOT EXISTS {table.rsplit('.', 1)[0]}")
    spark.sql(plan["create"])
    args = {"first": first, "last": last} if by else {}
    rows = spark.sql(plan["sql"], args=args)
    rows = rows.select(*spark.table(table).columns).coalesce(1).cache()
    made = rows.count()
    if made == 0:                      # 空の結果で上書きしない
        sys.exit(f"{name} の {period} は、元のデータがありません")
    # 期間の区分だけを、一度に入れ替える。何度動かしても、同じ結果になる
    inside = col(by).between(first, last) if by else lit(True)
    rows.writeTo(table).overwrite(inside)
    read = [s.metrics() for s in scans(rows._jdf.queryExecution().executedPlan())]
    rows.unpersist()
    report[name] = {"rows": made, "read_rows": sum(m.apply("numOutputRows").value() for m in read),
                    "read_bytes": sum(m.apply("totalDataFileSize").value() for m in read),
                    "task_ms": task_ms() - worked, "seconds": round(time.time() - began, 1)}
failed = []
for name, plan in audited.items():
    rows = spark.table("shiosai." + plan["table"])    # 枝の、表の全体
    found = gate.failures(rows, plan["checks"])
    failed += [f"{name} の「{k}」が {v:,} 行" for k, v in found.items() if v]
if failed:
    sys.exit("合格しなかったので、公開しません：" + "、".join(failed))
if audited:
    gate.publish(*("shiosai." + p["table"] for p in audited.values()))
result(**report)
