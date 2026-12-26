"""拡張の仕組みで書いた優先度の規則：朝 6 時の締切まで 1 時間を切ったら、重みを上げる。"""
from datetime import timedelta

import pendulum

from airflow._shared.timezones import timezone
from airflow.plugins_manager import AirflowPlugin
from airflow.policies import hookimpl
from airflow.task.priority_strategy import PriorityWeightStrategy


def weight_now(normal):
    now = timezone.utcnow()
    today = pendulum.instance(now).in_timezone("Asia/Tokyo")
    due = today.replace(hour=6, minute=0, second=0)
    return 1000 if due - now <= timedelta(hours=1) else normal


class NearDeadline(PriorityWeightStrategy):
    def get_weight(self, ti):
        return weight_now(ti.task.priority_weight)


class ShiosaiPriorityPlugin(AirflowPlugin):
    name = "shiosai_priority"
    priority_weight_strategies = [NearDeadline]


class Policy:
    """cluster policy。本番では airflow_local_settings.py に、同じ名前の関数を書く"""

    @staticmethod
    @hookimpl
    def task_instance_mutation_hook(task_instance, dag_run):
        if dag_run and dag_run.dag_id == "daily_gmv":
            task_instance.priority_weight = weight_now(task_instance.priority_weight)
