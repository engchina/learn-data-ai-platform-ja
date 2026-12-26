"""第34章：同じ時刻に始まる DAG を、たくさん作って載せる

    python3 labs/ch34/make.py 50                 many_000 から many_049 まで。3 分ごとに始まる
    python3 labs/ch34/make.py 50 --slow 2        読むだけで 2 秒かかるファイルにする
    python3 labs/ch34/make.py 0                  片付ける（ファイルと、DB に残る many_* の実行の記録を消す）
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "airflow"))
from api import session  # noqa: E402

K = ["kubectl", "--context", "kind-shiosai-a", "-n", "airflow"]
FILE = '''import time
from datetime import datetime

from airflow.sdk import DAG, task

time.sleep({slow})      # ファイルの上のほうで重い処理をする、悪い例の代わり

with DAG("many_{n:03}", schedule="*/3 * * * *", catchup=False,
         start_date=datetime(2026, 1, 1), tags=["第34章"]):
    @task
    def work():
        print("終わり")

    work()
'''


def deliver():
    """Pod に注釈を付けて、ファイルを早く届ける。dag-processor の Pod から見えるファイルの数を返す"""
    for pod in kubectl("get", "pods", "-l", "component=dag-processor", "--field-selector=status.phase=Running", "-o", "name").split():
        kubectl("annotate", pod, f"shiosai/deployed={int(time.time())}", "--overwrite")
    return kubectl("exec", "deploy/airflow-dag-processor", "-c", "dag-processor", "--", "ls", "/opt/airflow/dags").count("many_")


def kubectl(*args, text=None):
    return subprocess.run([*K, *args], input=text, capture_output=True, text=True, check=True).stdout


p = argparse.ArgumentParser()
p.add_argument("number", type=int)
p.add_argument("--slow", type=float, default=0)
a = p.parse_args()
if a.number == 0:
    kubectl("delete", "configmap", "airflow-dags-many", "--ignore-not-found")
    while deliver():
        time.sleep(3)
    with session() as call:      # ファイルがなくなってから消す。先に消すと、読み直されて戻る
        dags = [d["dag_id"] for d in call("GET", "/dags?dag_id_pattern=many_%&limit=1000&exclude_stale=false")["dags"]]
        for dag in dags:
            call("DELETE", f"/dags/{dag}")
    print(f"消しました：{len(dags)} 個の DAG と、その実行の記録")
else:
    files = {f"many_{n:03}.py": FILE.format(n=n, slow=a.slow) for n in range(a.number)}
    kubectl("apply", "--server-side", "--force-conflicts", "-f", "-", text=json.dumps(
        {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": "airflow-dags-many"}, "data": files}))
    while deliver() != a.number:
        time.sleep(1)
    print(f"載せました：{a.number} 個のファイル")
