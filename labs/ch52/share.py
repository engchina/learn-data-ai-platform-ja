"""毎朝の集計を、別々に動かしたときと、まとめて動かしたときで、使ったコアの時間と費用を比べる（第52章）

    share.py [回数]     試しの名前空間 mart_cost に作る。終わったら、DAG を元の形に戻す
"""
import json
import statistics
import subprocess
import sys

from jobs import LABS, measure, session, table

RATE = json.loads((LABS / "ch52/rates.json").read_text())
TO = ["--to", "mart_cost"]
PLANS = {"別々": TO, "まとめた": [*TO, "--share", "--bundle"]}
NOW = ["--share", "--bundle", "--audit", "--lineage"]      # 第40章で決めた、いまの形


def deploy(options):
    subprocess.run([LABS / "dataspec/ds.sh", "build", *options], check=True, capture_output=True)
    subprocess.run([LABS / "airflow/deploy.sh"], check=True, capture_output=True)


got = {name: [] for name in PLANS}
try:
    for _ in range(int((sys.argv[1:] or [1])[0])):
        for name, options in PLANS.items():
            deploy(options)
            with session() as call:
                jobs, seconds = measure(call, "2026-11-30")
            core, gb = (sum(j[k] for j in jobs.values()) for k in ("core_seconds", "gb_seconds"))
            yen = (core * RATE["cpu_core_hour"] + gb * RATE["memory_gb_hour"]) / 3600
            got[name].append([len(jobs), core, gb, sum(sum(j["made"].values()) for j in jobs.values()), seconds, yen * RATE["runs_per_month"]])
finally:
    deploy(NOW)
HEAD = ["Spark のジョブ", "コア秒", "GB 秒", "集計の秒", "全体の秒", "円／月"]
table([["", *PLANS]] + [[title, *(f"{statistics.median(x[i] for x in got[p]):,.{int(i == 5)}f}" for p in PLANS)] for i, title in enumerate(HEAD)])
