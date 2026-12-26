"""仕様（labs/dataspec/specs/）から作ったファイル。直すのは仕様のほう

作り直す：labs/dataspec/ds.sh build
"""
from datetime import datetime, timedelta

from airflow.sdk import DAG, Asset, CronPartitionTimetable, Param
from shiosai_spark import SparkJobOperator

SPACE = "mart"


def make(owner, *names):
    """names を続けて作るジョブ。タスクの名前は、先頭のもの"""
    return SparkJobOperator(
        task_id=names[0], owner=owner, pool="datasets", program="dataset.py",
        lineage=True,
        arguments=[",".join(names),
                   "{{ params.period or dag_run.partition_key }}"],
        outlets=[Asset(name=f"{SPACE}.{name}",
                       uri=f"iceberg://shiosai/{SPACE}/{name}")
                 for name in names],
        execution_timeout=timedelta(minutes=30))


with DAG(
    "datasets",
    # 毎朝 4 時半に、前の日の分を動かす
    schedule=CronPartitionTimetable(
        "30 4 * * *", timezone="Asia/Tokyo",
        run_offset=-1, key_format="%Y-%m-%d"),
    start_date=datetime(2026, 9, 1),
    end_date=datetime(2026, 12, 2),      # 本書の注文は 11 月 30 日まで
    catchup=False,
    max_active_runs=1,                   # 月の表を、二つの日が同時に作り直さない
    params={"period": Param(             # 過去の分をまとめて作り直すときの期間
        None, type=["null", "string"], description="年-月-日/年-月-日")},
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["データセット"],
):
    daily_sales = make("営業", "daily_sales", "keiri_sales_by_day")
    seller_daily_sales = make("分析",
        "seller_daily_sales",
        "daily_item_sales",
        "seller_monthly_sales",
        "shop_revenue",
        "top_sellers")
    shared_day_category = make("基盤",
        "shared_day_category",
        "category_daily_sales",
        "daily_gmv",
        "category_monthly_sales",
        "finance_report")
