"""第33章：載せる前に、すべての DAG が読めることを確かめる"""
from airflow.dag_processing.dagbag import DagBag


def bag():
    return DagBag("/opt/airflow/dags")


def test_all_dags_load():
    assert bag().import_errors == {}


def test_daily_gmv_shape():
    dag = bag().dags["daily_gmv"]
    assert dag.task_dict["aggregate"].downstream_task_ids == {"check"}
    assert dag.task_dict["aggregate"].retries == 2
