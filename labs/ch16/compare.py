"""第16章：同じジョブを YARN と Kubernetes へ交互に送り、時間と使った資源を比べる

    python3 labs/ch16/compare.py <回数>

送ってから終わるまでの時間は、この端末で測る。中の時間は、Spark の履歴（18080）から取る。
"""
import json
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

JOBS = "hdfs:///shiosai/jobs"
SAME = ["--conf", "spark.executor.memoryOverhead=512m", "--conf", "spark.driver.memoryOverhead=512m"]
WORK = {"daily_sales": ["--py-files", f"{JOBS}/tables.py", f"{JOBS}/daily_sales.py"],
        "revisit": ["--py-files", f"{JOBS}/tables.py,{JOBS}/measure.py", f"{JOBS}/revisit.py", "4"]}
HERE = str(Path(__file__).parent)


def ask(path):
    return json.load(urllib.request.urlopen(f"http://localhost:18080/api/v1/applications{path}"))


def run(where, args):
    """ジョブを送って待ち、(送った時刻, 戻った時刻, 履歴のアプリ) を返す"""
    before = {a["id"] for a in ask("")}
    command = (["docker", "exec", "-e", "HADOOP_USER_NAME=batch", "shiosai-spark", "spark-submit", "--deploy-mode", "cluster"]
               if where == "YARN" else [f"{HERE}/submit.sh", "batch"])
    began = time.time()
    done = subprocess.run([*command, *SAME, *args], capture_output=True, text=True)
    back = time.time()
    if done.returncode or (where != "YARN" and "Succeeded" not in done.stdout):
        raise SystemExit(f"{where} のジョブが失敗しました\n{done.stderr[-1000:]}")
    for _ in range(30):              # 履歴に出るまで、少し時間がかかる
        new = [a for a in ask("") if a["id"] not in before and a["attempts"][0]["completed"]]
        if new:
            return began, back, new[0]
        time.sleep(2)
    raise SystemExit("履歴に出ません")


def when(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%fGMT").replace(tzinfo=timezone.utc).timestamp()


def history(app):
    """履歴から、{start・end アプリの始まりと終わりの時刻, ready 計算する係がそろうまで, cores コア×秒} を返す"""
    last = app["attempts"][0]
    base = "/" + app["id"] + (f"/{last['attemptId']}" if "attemptId" in last else "")
    start, end = when(last["startTime"]), when(last["endTime"])
    workers = [e for e in ask(f"{base}/allexecutors") if e["id"] != "driver"]
    return {"ready": max(when(e["addTime"]) for e in workers) - start, "start": start, "end": end,
            "cores": sum(e["totalCores"] * ((when(e["removeTime"]) if "removeTime" in e else end) - when(e["addTime"])) for e in workers)}


times = int(sys.argv[1])
print(f"{times} 回ずつの中央値（最小〜最大）")
for job, args in WORK.items():
    rows = {"YARN": [], "Kubernetes": []}
    for _ in range(times):
        for where in rows:
            began, back, app = run(where, args)
            h = history(app)
            rows[where].append({"total": back - began, "before": h["start"] - began, "work": h["end"] - h["start"],
                                "after": back - h["end"], "ready": h["ready"], "cores": h["cores"]})
    for where, found in rows.items():
        def show(key):
            values = [r[key] for r in found]
            return f"{median(values):.1f}（{min(values):.1f}〜{max(values):.1f}）"
        print(f"{job} を {where} で：全体 {show('total')} 秒\n"
              f"  始まる前 {show('before')}、アプリ {show('work')}、終わった後 {show('after')} 秒\n"
              f"  係がそろうまで {show('ready')} 秒、{show('cores')} コア秒", flush=True)
