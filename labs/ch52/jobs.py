"""毎朝の集計（DAG の datasets）を一回動かし、データセットごとに、使ったコアと GB の時間を測る

    python3 labs/ch52/jobs.py <区分> [保存するファイル]

ジョブが予約していた量と時間は、YuniKorn が覚えている（終わってから 30 秒の間だけ見せる）。
一つのジョブが続けて作ったデータセットには、かかった秒数の割合で分ける。
"""
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

LABS = Path(__file__).parents[1]
sys.path[:0] = [str(LABS / "airflow"), str(LABS / "monitoring")]
from api import log, session  # noqa: E402
from ask import table  # noqa: E402

YUNIKORN = "/api/v1/namespaces/yunikorn/services/yunikorn-service:9080/proxy/ws/v1/partition/default/applications/active"


def running(began, seen):
    """began の後に出たジョブの、ここまでの使った量を、seen に書く"""
    raw = subprocess.run(["kubectl", "--context", "kind-shiosai-a", "get", "--raw", YUNIKORN], capture_output=True, text=True).stdout
    for app in json.loads(raw or "[]") or []:
        name, used = app["applicationID"], app.get("resourceHistory", {}).get("resourceUsage", {})
        if name.startswith("datasets-") and app["submissionTime"] / 1e9 >= began - 1 and used:
            seen[name] = {"core_seconds": sum(u["vcore"] for u in used.values()) / 1000, "gb_seconds": sum(u["memory"] for u in used.values()) / 2**30}


def measure(call, period):
    """一回動かす。{ジョブ: {使った量, データセット: 秒数}} と、全体の秒数を返す"""
    began, seen = time.time(), {}
    body = {"conf": {"period": period}} if "/" in period else {"partition_key": period}
    run = call("POST", "/dags/datasets/dagRuns", {"logical_date": None, **body})["dag_run_id"]
    path = f"/dags/datasets/dagRuns/{run}"
    while (state := call("GET", path))["state"] in ("queued", "running"):
        running(began, seen)
        time.sleep(2)
    if state["state"] != "success":
        sys.exit(f"{run} が失敗しました")
    time.sleep(5)                         # 最後のジョブの Pod が、消え終わるのを待つ
    running(began, seen)
    jobs = {}
    for task in {t["task_id"] for t in call("GET", path + "/taskInstances")["task_instances"]}:
        lines = [x["event"] for x in log(call, "datasets", task, run)]
        driver = next(x.split()[1] for x in lines if x.startswith("ドライバー "))
        made = json.loads(next(x[3:] for x in lines if x.startswith("結果 ")))
        jobs[driver] = {**seen[driver], "made": {n: m["seconds"] for n, m in made.items()}}
    first, last = (datetime.fromisoformat(state[k].replace("Z", "+00:00")) for k in ("start_date", "end_date"))
    return jobs, (last - first).total_seconds()


def share(jobs):
    """ジョブの使った量を、データセットに分ける"""
    out = {}
    for job in jobs.values():
        whole = sum(job["made"].values())
        for name, seconds in job["made"].items():
            out[name] = {k: job[k] * seconds / whole for k in ("core_seconds", "gb_seconds")}
    return out


if __name__ == "__main__":
    with session() as call:
        jobs, seconds = measure(call, sys.argv[1])
    print(f"ジョブ {len(jobs)}、全体で {seconds:.0f} 秒")
    table([["コア秒", "GB 秒", "集計の秒", "作ったデータセット"]] + [
        [f"{j['core_seconds']:,.0f}", f"{j['gb_seconds']:,.0f}", f"{sum(j['made'].values()):.0f}", f"{len(j['made'])} 本（{next(iter(j['made']))} など）"] for j in jobs.values()])
    if len(sys.argv) > 2:
        to = Path(sys.argv[2]).expanduser()
        to.parent.mkdir(exist_ok=True)
        to.write_text(json.dumps(share(jobs), indent=1))
        print(f"{to.name} に、データセット {len(share(jobs))} 本の分を書きました")
