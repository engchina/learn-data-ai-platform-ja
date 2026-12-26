"""第33章の実験：60 秒かかる仕事を四つ出す。待つ場所だけが違う二つの DAG"""
from airflow.sdk import DAG
from shiosai_spark import SparkJobOperator

for name, deferrable in [("wait_in_pod", False), ("wait_in_triggerer", True)]:
    with DAG(name, schedule=None, tags=["第33章"]):
        for n in range(4):
            SparkJobOperator(
                task_id=f"job{n}", program="wait.py", arguments=[60],
                pool="spark", deferrable=deferrable)
