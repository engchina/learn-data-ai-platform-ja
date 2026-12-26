"""第32章：部品ごとに、DB の接続先・DAG のファイル・Pod を作る権限を持つかと、使っているメモリーを並べる"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "monitoring"))
from ask import table  # noqa: E402

K = ["kubectl", "--context", "kind-shiosai-a", "-n", "airflow"]
MARK = {True: "あり", False: "-"}


def run(*args, text=None):
    return subprocess.run([*K, *args], capture_output=True, text=True, input=text).stdout


def row(name, spec, memory):
    c = spec["containers"][0]
    db = [e for e in c.get("env", []) if e["name"] == "AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"]
    account = f"--as=system:serviceaccount:airflow:{spec['serviceAccountName']}"
    return [name, MARK[bool(db) and "valueFrom" in db[-1]], MARK[any(m["name"] == "dags" for m in c["volumeMounts"])],
            MARK[run("auth", "can-i", "create", "pods", account).strip() == "yes"], memory]


rows, total = [["部品", "DB", "DAG のファイル", "Pod を作る", "メモリー（MiB）"]], 0
for name in ("api-server", "scheduler", "dag-processor", "triggerer"):
    pod = json.loads(run("get", "pods", "-l", f"component={name}", "-o", "json"))["items"][0]
    used = int(run("exec", pod["metadata"]["name"], "-c", name, "--", "cat", "/sys/fs/cgroup/memory.current")) // 2**20
    rows.append(row(name, pod["spec"], str(used)))
    total += used
# タスクの Pod はいつもはないので、ひな型から作られる形を見る
template = json.loads(run("get", "configmap", "airflow-config", "-o", "json"))["data"]["pod_template_file.yaml"]
rows.append(row("タスクの Pod", json.loads(run("create", "--dry-run=client", "-o", "json", "-f", "-", text=template))["spec"], "-"))
table(rows)
print(f"合計 {total:,} MiB")
