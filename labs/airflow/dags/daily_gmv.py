"""第33章：日次の流通総額を集計し、合っていれば公開する。公開をきっかけに、表を片付ける"""
from datetime import datetime, timedelta

from airflow.sdk import (
    DAG, Asset, CronPartitionTimetable, MonthWindow, PartitionedAssetTimetable,
    RollupMapper, StartOfMonthMapper, task)
from shiosai_spark import SparkJobOperator

GMV = Asset(name="mart.daily_gmv", uri="iceberg://shiosai/mart/daily_gmv")

with DAG(
    "daily_gmv",
    # 毎朝 4 時に、前の日の分を動かす
    schedule=CronPartitionTimetable(
        "0 4 * * *", timezone="Asia/Tokyo",
        run_offset=-1, key_format="%Y-%m-%d"),
    start_date=datetime(2026, 9, 1),
    end_date=datetime(2026, 12, 2),      # 本書の注文は 11 月 30 日まで
    catchup=False,
    max_active_runs=3,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["第33章"],
):
    aggregate = SparkJobOperator(
        task_id="aggregate", program="daily_gmv.py",
        arguments=["{{ dag_run.partition_key }}"],
        execution_timeout=timedelta(minutes=30))

    @task(outlets=[GMV])
    def check(made):
        """元の注文と、件数と合計が同じときだけ、公開する"""
        print(f"{made['day']}：{made['orders']:,} 件、{made['gmv']:,} 円")
        if (made["orders"], made["gmv"]) != (
                made["source_orders"], made["source_gmv"]):
            raise ValueError(f"元の注文と合いません：{made}")

    check(aggregate.output)

with DAG(
    "daily_gmv_care",
    # 日ごとの更新を月ごとに集め、その月の全部の日がそろったら動かす
    schedule=PartitionedAssetTimetable(
        assets=GMV,
        default_partition_mapper=RollupMapper(
            upstream_mapper=StartOfMonthMapper(input_format="%Y-%m-%d"),
            window=MonthWindow())),
    max_active_runs=1,
    tags=["第33章"],
):
    SparkJobOperator(
        task_id="maintain", program="maintain.py",
        arguments=["mart.daily_gmv"],
        execution_timeout=timedelta(minutes=30))
