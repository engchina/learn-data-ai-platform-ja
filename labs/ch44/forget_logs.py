"""第44章：DAG train_model のログを、RustFS から消す。Airflow の Pod の中で動かす"""
from airflow.providers.amazon.aws.hooks.s3 import S3Hook

hook = S3Hook("airflow_logs")
if keys := hook.list_keys("shiosai-airflow", prefix="logs/dag_id=train_model/"):
    hook.delete_objects("shiosai-airflow", keys)
