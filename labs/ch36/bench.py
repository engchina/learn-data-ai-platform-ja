"""一列に並んだタスクの DAG で、実行を一つ作る時間を測る（7 回の中央値）。"""
import os
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"] = f"sqlite:///{os.environ['AIRFLOW_HOME']}/bench.db"
sys.path.append(str(Path(__file__).resolve().parents[1] / "ch35"))

from world import DAG, JST, EmptyOperator, new_run, settings, sync_dag_to_db, timedelta  # noqa: E402

from airflow.utils.db import resetdb  # noqa: E402

resetdb()
session = settings.Session()
for tasks in (100, 1000, 2000):
    with DAG(f"chain_{tasks}", schedule=None, start_date=datetime(2026, 1, 1, tzinfo=JST)) as dag:
        previous = None
        for i in range(tasks):
            task = EmptyOperator(task_id=f"t{i:04}")
            if previous:
                previous >> task
            previous = task
    dag = sync_dag_to_db(dag, session=session)
    times = []
    for day in range(7):
        began = time.perf_counter()
        new_run(dag, datetime(2026, 12, 1, tzinfo=JST) + timedelta(days=day), session)
        times.append(time.perf_counter() - began)
    print(f"タスク {tasks:>4} 個：{statistics.median(times):.2f} 秒")
