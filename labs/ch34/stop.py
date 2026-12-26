"""第34章：多数のタスクが始まる途中で、スケジューラーを一つ強制的に止める。続き方と、二重に動いた数を調べる

    python3 labs/ch34/stop.py <呼び名> [--ticks 3] [--after 15]     --keep を付けると、止めずに同じものを測る
"""
import argparse
import json
import statistics
import subprocess
import time

from measure import K, OUT, Pods, db, longest_gap, pause, table, ticks


def schedulers():
    out = subprocess.run([*K, "get", "pods", "-l", "component=scheduler", "--field-selector=status.phase=Running", "-o", "name"],
                         capture_output=True, text=True).stdout
    return sorted(out.split())


p = argparse.ArgumentParser()
p.add_argument("name")
p.add_argument("--ticks", type=int, default=3)
p.add_argument("--after", type=int, default=15, help="始まる時刻から何秒後に止めるか")
p.add_argument("--keep", action="store_true")
a = p.parse_args()
number = int(db("SELECT count(*) FROM dag WHERE dag_id LIKE 'many_%' AND NOT is_stale")[0][0])
watch = Pods()
watch.start()
stopped = {}
pause(False)
try:
    for _ in range(a.ticks):
        tick = (int(time.time()) // 180 + 1) * 180
        time.sleep(tick + a.after - time.time())
        stopped[tick] = time.time()
        if not a.keep:
            subprocess.run([*K, "delete", schedulers()[0], "--force", "--grace-period=0"], capture_output=True)
        while f"{tick}.000000" not in ticks(tick - 1, number):
            time.sleep(2)
finally:
    pause(True)
watch.on = False
watch.join()

gaps, lasts, runs, pods, tries = [], [], [], [], []
for tick, cut in stopped.items():
    rows = db(f"""
        SELECT r.dag_id, r.run_id, extract(epoch FROM t.start_date), r.state, t.try_number
        FROM dag_run r JOIN task_instance t USING (dag_id, run_id)
        WHERE r.dag_id LIKE 'many_%' AND r.run_type = 'scheduled' AND r.run_after = to_timestamp({tick})""")
    begins = sorted(float(r[2]) for r in rows)
    gaps.append(longest_gap(begins, cut))
    lasts.append(begins[-1] - tick)
    runs.append(sum(r[3] == "success" for r in rows))
    pods += [len(watch.seen.get((r[0], r[1]), {})) for r in rows]
    tries += [int(r[4]) for r in rows]
base = json.loads((OUT / "base.json").read_text())
table([["", "空白", "最後の一つ", "成功", "実行", "Pod が二つ", "やり直し"],
       ["止めない（base）", f"{base['gap']:.1f}", f"{base['last']:.1f}", *"----"],
       [a.name, *(f"{statistics.median(x):.1f}" for x in (gaps, lasts)), str(sum(runs)), f"{len(tries)}/{number * a.ticks}",
        str(sum(n > 1 for n in pods)), str(sum(n > 1 for n in tries))]])
print("空白の 3 回：" + "、".join(f"{g:.1f}" for g in gaps))
OUT.mkdir(parents=True, exist_ok=True)
(OUT / f"stop-{a.name}.json").write_text(json.dumps({
    "gap": statistics.median(gaps), "success": sum(runs), "runs": len(tries), "wanted": number * a.ticks,
    "two_pods": sum(n > 1 for n in pods)}))
