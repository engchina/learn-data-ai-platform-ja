"""第47章：サーバー ranker を、この端末から使う"""
import contextlib
import http.client
import json
import subprocess
import sys
import threading
import time

K = ["kubectl", "--context", "kind-shiosai-a", "-n", "ml"]


def run(*args, stdin=None):
    return subprocess.run([*K, *args], input=stdin, capture_output=True, text=True, check=True).stdout


def pods():
    """動いている Pod の名前"""
    found = json.loads(run("get", "pod", "-l", "app=ranker", "-o", "json"))["items"]
    return [p["metadata"]["name"] for p in found if "deletionTimestamp" not in p["metadata"]]


@contextlib.contextmanager
def connect():
    """すべての Pod につなぐ。Pod ごとの call(道, 中身) の一覧を返す"""
    opened = [subprocess.Popen([*K, "port-forward", f"pod/{p}", ":8000"], stdout=subprocess.PIPE, text=True) for p in pods()]
    try:
        yield [caller(int(p.stdout.readline().split("127.0.0.1:")[1].split()[0])) for p in opened]
    finally:
        for p in opened:
            p.terminate()


def caller(port):
    """つないだままの HTTP の接続を、スレッドごとに一つ使う"""
    mine = threading.local()

    def call(path, body=None):
        if not hasattr(mine, "http"):
            mine.http = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        data = None if body is None else json.dumps(body)
        mine.http.request("GET" if data is None else "POST", path, data, {"Content-Type": "application/json"})
        answer = mine.http.getresponse()
        text = answer.read()
        if answer.status != 200:
            raise RuntimeError(f"{path}：{answer.status} {text[:200]}")
        return json.loads(text)
    return call


def rollout():
    """いまの割り当ての設定"""
    return json.loads(json.loads(run("get", "configmap", "ranker-rollout", "-o", "json"))["data"]["rollout.json"])


def set_rollout(**changes):
    """割り当ての設定を変え、すべての Pod に届くまで待つ"""
    config = rollout() | changes
    body = {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": "ranker-rollout"},
            "data": {"rollout.json": json.dumps(config, ensure_ascii=False)}}
    run("apply", "-f", "-", stdin=json.dumps(body))
    for p in pods():                                 # Pod に注釈を付けると、すぐに届く
        run("annotate", "pod", p, f"shiosai/rollout={time.time_ns()}", "--overwrite")
    with connect() as calls:
        while any(call("/rollout") != config for call in calls):
            time.sleep(0.5)
    return config


if __name__ == "__main__":
    # py.sh ranker_client.py [champion=1 challenger=2 percent=50 …]  設定を変えて、いまの設定を表示する
    changes = dict(a.split("=", 1) for a in sys.argv[1:])
    if "percent" in changes:
        changes["percent"] = int(changes["percent"])
    if changes:
        set_rollout(**changes)
    print(json.dumps(rollout(), ensure_ascii=False))
