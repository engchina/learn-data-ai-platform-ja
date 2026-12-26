"""第14章：照会を動かし、行数、読んだファイルの数と量、時間を表示する。

    labs/ch13/submit.sh labs/ch14/scan.py "題" "SELECT ..." ["題" "SELECT ..."]…
"""
import sys
import time

from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("scan").getOrCreate()
spark.sql("SELECT count(*) FROM lake.market.orders").collect()   # 最初の照会だけにかかる準備の時間を除く


def leaves(plan):
    """実行した計画の、いちばん下（表を読む所）を集める。AQE の包みは、開いてから進む"""
    if plan.getClass().getSimpleName() == "AdaptiveSparkPlanExec":
        return leaves(plan.executedPlan())
    if plan.getClass().getSimpleName().endswith("QueryStageExec"):
        return leaves(plan.plan())
    children = plan.children()
    return [plan] if children.size() == 0 else [x for i in range(children.size()) for x in leaves(children.apply(i))]


for title, sql in zip(sys.argv[1::2], sys.argv[2::2]):
    seconds = []
    for _ in range(3):
        frame = spark.sql(sql)
        began = time.time()
        rows = frame.collect()
        seconds.append(time.time() - began)
    total = {}
    for leaf in leaves(frame._jdf.queryExecution().executedPlan()):
        for name in ("resultDataFiles", "totalDataFileSize", "resultDeleteFiles"):
            metric = leaf.metrics().get(name)
            if metric.isDefined():
                total[name] = total.get(name, 0) + metric.get().value()
    print(f"{title}：データのファイル {total.get('resultDataFiles', 0):,}、削除ファイル {total.get('resultDeleteFiles', 0):,}、"
          f"{total.get('totalDataFileSize', 0) / 2**20:.1f} MB、{sorted(seconds)[1]:.2f} 秒　答え {', '.join(map(str, rows[0]))}", flush=True)
