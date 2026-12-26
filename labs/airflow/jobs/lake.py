"""Airflow から出す Spark のプログラムが、共に使う部分"""
import json
import os

from pyspark.sql import SparkSession


def session():
    """カタログ shiosai につないだ Spark。認証情報は、Secret から環境変数で受け取る"""
    return (SparkSession.builder
            .config("spark.sql.catalog.shiosai.credential", os.environ["POLARIS_CREDENTIAL"])
            .getOrCreate())


def result(**values):
    """結果を Airflow へ返す。Pod の終わりの伝言に書くと、オペレーターが読む"""
    text = json.dumps(values, ensure_ascii=False)
    print(f"結果 {text}", flush=True)
    with open("/dev/termination-log", "w") as f:
        f.write(text)
