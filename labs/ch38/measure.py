"""第38章：まとめる前と後の DAG を、交代で動かして比べる

    python3 labs/ch38/measure.py [繰り返す回数]
"""
import json
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

LABS = Path(__file__).parents[1]
sys.path[:0] = [str(LABS / "airflow"), str(LABS / "monitoring")]
from api import log, session  # noqa: E402
from ask import table  # noqa: E402

PLANS = {"前": ["--to", "mart"], "まとめた": ["--to", "mart_check", "--share"], "一緒に動かす": ["--to", "mart_check", "--share", "--bundle"]}
PERIOD = "2026-09-01/2026-11-30"


def measure(call):
    run = call("POST", "/dags/datasets/dagRuns", {"logical_date": None, "conf": {"period": PERIOD}})["dag_run_id"]
    path = f"/dags/datasets/dagRuns/{run}"
    while (state := call("GET", path))["state"] in ("queued", "running"):
        time.sleep(3)
    if state["state"] != "success":
        sys.exit(f"{run} が失敗しました")
    tasks = [t["task_id"] for t in call("GET", path + "/taskInstances")["task_instances"]]
    expected = (LABS / "airflow/dags/datasets.py").read_text().count(" = make(")
    if len(tasks) != expected:             # 前の計画の DAG が動いていたら、測り直す
        sys.exit(f"タスクが {len(tasks)} です（本来は {expected}）")
    made = {}
    for task in tasks:
        line = next(x["event"] for x in log(call, "datasets", task, run) if x["event"].startswith("結果 "))
        made |= json.loads(line[3:])
    total = lambda key: sum(m[key] for m in made.values())
    began, ended = (datetime.fromisoformat(state[k].replace("Z", "+00:00")) for k in ("start_date", "end_date"))
    return [len(made), len(tasks), total("read_rows"), total("read_bytes") / 2**20, total("task_ms") / 1000, total("seconds"), (ended - began).total_seconds()]


got = {name: [] for name in PLANS}
for _ in range(int((sys.argv[1:] or [3])[0])):
    for name, options in PLANS.items():
        subprocess.run([LABS / "dataspec/ds.sh", "build", *options], check=True, capture_output=True)
        subprocess.run([LABS / "airflow/deploy.sh"], check=True, capture_output=True)
        with session() as call:
            got[name].append(measure(call))
HEAD = ["データセット", "Spark のジョブ", "読んだ行", "読んだ量（MB）", "係が働いた秒", "集計の秒", "全体の秒"]
table([["", *PLANS]] + [[title, *(f"{statistics.median(x[i] for x in got[p]):,.{int(i == 3)}f}" for p in PLANS)] for i, title in enumerate(HEAD)])
print("全体の秒の、最小と最大：" + "、".join(f"{p} {min(x[-1] for x in got[p]):.0f}〜{max(x[-1] for x in got[p]):.0f}" for p in PLANS))
