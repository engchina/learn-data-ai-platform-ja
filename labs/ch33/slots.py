"""第33章：待つ場所の違う二つの DAG を順に動かし、待つ間に使ったものを比べる

    python3 labs/ch33/slots.py [繰り返す回数]
"""
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

LABS = Path(__file__).parents[1]
sys.path[:0] = [str(LABS / "airflow"), str(LABS / "monitoring")]
from api import session  # noqa: E402
from ask import table  # noqa: E402

K = ["kubectl", "--context", "kind-shiosai-a"]
EVERY = 2


def running(namespace, label):
    out = subprocess.run([*K, "-n", namespace, "get", "pods", "-l", label, "-o", "json"], capture_output=True, text=True).stdout
    return sum(p["status"]["phase"] == "Running" for p in json.loads(out)["items"])


def measure(call, dag):
    """終わるまで 2 秒ごとに数える。(タスクの Pod, 使用中の枠, Spark のジョブ) の列と、かかった時間"""
    run = call("POST", f"/dags/{dag}/dagRuns", {"logical_date": None})["dag_run_id"]
    begin, seen = time.time(), []
    while True:
        tick = time.time()
        seen.append((running("airflow", f"dag_id={dag}"), call("GET", "/pools/spark")["occupied_slots"], running("lakehouse", "made-by=airflow")))
        state = call("GET", f"/dags/{dag}/dagRuns/{run}")["state"]
        if state in ("success", "failed"):
            break
        time.sleep(max(0, EVERY - (time.time() - tick)))
    if state == "failed":
        sys.exit(f"{dag} が失敗しました")
    return seen, time.time() - begin


rows = [["DAG", "全体", "ジョブ", "タスクの Pod", "枠の延べ", "Pod の延べ"]]
with session() as call:
    for dag in ("wait_in_pod", "wait_in_triggerer"):
        got = []
        for _ in range(int((sys.argv[1:] or [3])[0])):
            seen, took = measure(call, dag)
            step = took / len(seen)
            got.append((took, max(s[2] for s in seen), max(s[0] for s in seen),
                        sum(s[1] for s in seen) * step, sum(s[0] for s in seen) * step))
        rows.append([dag, *(f"{statistics.median(x):.0f}" for x in zip(*got))])
table(rows)
