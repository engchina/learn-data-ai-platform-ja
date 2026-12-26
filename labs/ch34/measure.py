"""第34章：many_* の DAG を動かし、始まる時刻からタスクが始まるまでを、五つに分けて測る

    python3 labs/ch34/measure.py <呼び名> [--ticks 3]     3 回分の時刻を待って測り、.lab/ch34/<呼び名>.json に残す
    python3 labs/ch34/measure.py --compare base batch …   残した結果を並べる
"""
import argparse
import json
import statistics
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path[:0] = [str(ROOT / "labs/airflow"), str(ROOT / "labs/monitoring")]
from api import session  # noqa: E402
from ask import table  # noqa: E402

OUT = ROOT / ".lab/ch34"
K = ["kubectl", "--context", "kind-shiosai-a", "-n", "airflow"]
PARTS = ["作る", "順番", "頼む", "動く", "始まる"]


def db(sql):
    out = subprocess.run([str(ROOT / "labs/airflow/db.sh"), sql, "-At"], capture_output=True, text=True, check=True).stdout
    return [line.split("|") for line in out.splitlines()]


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


class Pods(threading.Thread):
    """タスクの Pod を 1 秒ごとに見て、作られた時刻と、動き始めた時刻を覚える"""

    def __init__(self):
        super().__init__(daemon=True)
        self.seen, self.on = {}, True

    def run(self):
        while self.on:
            out = subprocess.run([*K, "get", "pods", "-l", "component=worker", "-o", "json"], capture_output=True, text=True).stdout
            for p in json.loads(out or '{"items": []}')["items"]:
                about, state = p["metadata"]["annotations"], (p["status"].get("containerStatuses") or [{}])[0].get("state", {})
                began = (state.get("running") or state.get("terminated") or {}).get("startedAt")
                key = (about["dag_id"], about["run_id"])
                self.seen.setdefault(key, {})[p["metadata"]["name"]] = (when(p["metadata"]["creationTimestamp"]), began and when(began))
            time.sleep(1)


def pause(value):
    """many_* をまとめて止める、動かす。接続は、使うたびに開く"""
    with session() as call:
        call("PATCH", "/dags?dag_id_pattern=many_%&limit=1000&update_mask=is_paused", {"is_paused": value})


def ticks(after, number):
    """after より後の時刻で、全部の DAG が終わったもの"""
    return [r[0] for r in db(f"""
        SELECT extract(epoch FROM run_after) FROM dag_run WHERE dag_id LIKE 'many_%' AND run_type = 'scheduled'
          AND run_after > to_timestamp({after}) GROUP BY 1
        HAVING count(*) FILTER (WHERE state IN ('success', 'failed')) = {number} ORDER BY 1""")]


def collect(tick, pods):
    """一つの時刻の、タスクごとの五つの長さ（秒）"""
    rows = []
    for dag, run, made, queued, began in db(f"""
            SELECT t.dag_id, t.run_id, extract(epoch FROM r.queued_at), extract(epoch FROM t.queued_dttm), extract(epoch FROM t.start_date)
            FROM task_instance t JOIN dag_run r USING (dag_id, run_id)
            WHERE r.dag_id LIKE 'many_%' AND r.run_type = 'scheduled' AND r.run_after = to_timestamp({tick})"""):
        for created, started in pods.get((dag, run), {}).values():
            if started:
                # Kubernetes の時刻は、秒より下が切り捨てられている。平均のずれの 0.5 秒を足して戻す
                marks = [float(tick), float(made), float(queued), created + 0.5, started + 0.5, float(began)]
                rows.append([b - a for a, b in zip(marks, marks[1:])])
    return rows


def longest_gap(begins, since):
    """since の後、新しいタスクが一つも始まらなかった、いちばん長い時間"""
    marks = [since, *sorted(b for b in begins if b > since)]
    return max(b - a for a, b in zip(marks, marks[1:]))


def show(names):
    rows = [["設定", *PARTS, "合計", "最後"]]
    for name in names:
        d = json.loads((OUT / f"{name}.json").read_text())
        rows.append([name, *(f"{x:.1f}" for x in d["parts"]), f"{d['middle']:.1f}", f"{d['last']:.1f}"])
    table(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("name", nargs="+")
    p.add_argument("--ticks", type=int, default=3)
    p.add_argument("--compare", action="store_true")
    a = p.parse_args()
    if a.compare:
        return show(a.name)
    number = int(db("SELECT count(*) FROM dag WHERE dag_id LIKE 'many_%' AND NOT is_stale")[0][0])
    watch = Pods()
    watch.start()
    pause(False)
    begin = time.time()
    try:
        while len(done := ticks(begin, number)) < a.ticks:
            time.sleep(3)
    finally:
        pause(True)
    watch.on = False
    watch.join()
    bursts = [collect(t, watch.seen) for t in done[:a.ticks]]
    middle = statistics.median
    result = {
        "tasks": number, "measured": [len(b) for b in bursts],
        "parts": [middle(middle(row[i] for row in b) for b in bursts) for i in range(5)],
        "middle": middle(middle(sum(row) for row in b) for b in bursts),
        "last": middle(max(sum(row) for row in b) for b in bursts),
        "gap": middle(longest_gap([sum(row) for row in b], 15) for b in bursts)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.name[0]}.json").write_text(json.dumps(result))
    print(f"{a.name[0]}：DAG {number} 個、{a.ticks} 回。測れたタスク：{result['measured']}")


if __name__ == "__main__":
    main()
