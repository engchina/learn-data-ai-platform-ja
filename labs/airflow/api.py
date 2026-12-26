"""Airflow の REST API を、この端末から使う

    python3 labs/airflow/api.py log <DAG> <タスク> [実行の番号]   タスクのログ（省くと、いちばん新しい実行）
    python3 labs/airflow/api.py run <DAG> [区分]                  一回動かす。区分（日付など）を選べる
    python3 labs/airflow/api.py stop <DAG>                        いちばん新しい実行を止める
    python3 labs/airflow/api.py get </dags など>                  API の返す JSON
"""
import base64
import contextlib
import json
import subprocess
import sys
import urllib.request
from urllib.parse import quote

K = ["kubectl", "--context", "kind-shiosai-a", "-n", "airflow"]


@contextlib.contextmanager
def session():
    """API サーバーにつなぎ、admin で認証する。call(方法, 道, 中身) を返す"""
    p = subprocess.Popen([*K, "port-forward", "svc/airflow-api-server", ":8080"], stdout=subprocess.PIPE, text=True)
    try:
        url = "http://127.0.0.1:" + p.stdout.readline().split("127.0.0.1:")[1].split()[0]
        secret = json.loads(subprocess.run([*K, "get", "secret", "airflow-admin", "-o", "json"], capture_output=True, check=True).stdout)
        headers = {"Content-Type": "application/json", "Accept": "application/json"}

        def call(method, path, body=None):
            data = None if body is None else json.dumps(body).encode()
            with urllib.request.urlopen(urllib.request.Request(url + path, data, headers, method=method), timeout=60) as r:
                raw = r.read()
            return json.loads(raw) if raw else None

        password = base64.b64decode(secret["data"]["password"]).decode()
        headers["Authorization"] = "Bearer " + call("POST", "/auth/token", {"username": "admin", "password": password})["access_token"]
        yield lambda method, path, body=None: call(method, "/api/v2" + path, body)
    finally:
        p.terminate()


def newest(call, dag):
    return call("GET", f"/dags/{dag}/dagRuns?order_by=-id&limit=1")["dag_runs"][0]["dag_run_id"]


def log(call, dag, task, run=None):
    """タスクのログの行。同じ名前のタスクが複数あれば、すべて"""
    run = run or newest(call, dag)
    base = f"/dags/{dag}/dagRuns/{quote(run)}/taskInstances"
    for ti in call("GET", base)["task_instances"]:
        if ti["task_id"] == task:
            path = f"{base}/{task}/logs/{ti['try_number']}?full_content=true&map_index={ti['map_index']}"
            yield from call("GET", path)["content"]


if __name__ == "__main__":
    with session() as call:
        if sys.argv[1] == "log":
            for line in log(call, *sys.argv[2:]):
                if line.get("logger") == "task.stdout":      # タスク自身が print した行だけ
                    print(line["event"])
        elif sys.argv[1] == "run":
            made = call("POST", f"/dags/{sys.argv[2]}/dagRuns", {"logical_date": None, "partition_key": (sys.argv[3:] or [None])[0]})
            print("始めました：" + made["dag_run_id"])
        elif sys.argv[1] == "stop":
            dag = sys.argv[2]
            print(call("PATCH", f"/dags/{dag}/dagRuns/{quote(newest(call, dag))}", {"state": "failed"})["state"])
        else:
            print(json.dumps(call("GET", sys.argv[2]), ensure_ascii=False, indent=1))
