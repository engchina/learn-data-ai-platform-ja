"""第40章：選んだデータセットの、選んだ期間だけをやり直す。決まった時刻には動かない"""
from datetime import timedelta

from airflow.sdk import DAG, Param
from shiosai_spark import SparkJobOperator

with DAG(
    "redo",
    schedule=None,
    max_active_runs=1,
    params={
        "datasets": Param(type="string", pattern="^[a-z_]+(,[a-z_]+)*$",
                          description="やり直す順に、, でつなぐ"),
        "period": Param(type="string", description="年-月-日/年-月-日")},
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["データセット"],
):
    SparkJobOperator(
        task_id="redo", pool="datasets", program="dataset.py", lineage=True,
        arguments=["{{ params.datasets }}", "{{ params.period }}"],
        execution_timeout=timedelta(minutes=30))
