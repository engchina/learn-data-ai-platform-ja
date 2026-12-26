"""第40章：一日分をすべて作り直したとき（datasets）と、影響する範囲だけのとき（redo）の、いちばん新しい実行を比べる

    python3 labs/ch40/cost.py
"""
import json
import sys
from pathlib import Path

LABS = Path(__file__).parents[1]
sys.path[:0] = [str(LABS / "airflow"), str(LABS / "monitoring")]
from api import log, newest, session  # noqa: E402
from ask import table  # noqa: E402

rows = [["", "データセット", "Spark のジョブ", "読んだ行", "係が働いた秒"]]
with session() as call:
    for title, dag in (("すべて", "datasets"), ("範囲だけ", "redo")):
        run, made = newest(call, dag), {}
        tasks = {t["task_id"] for t in call("GET", f"/dags/{dag}/dagRuns/{run.replace('+', '%2B')}/taskInstances")["task_instances"]}
        for task in tasks:
            line = next(x["event"] for x in log(call, dag, task, run) if x["event"].startswith("結果 "))
            made |= json.loads(line[3:])
        total = lambda key: sum(m[key] for m in made.values())
        rows.append([title, str(len(made)), str(len(tasks)), f"{total('read_rows'):,}", f"{total('task_ms') / 1000:.1f}"])
table(rows)
