"""第18章：移行のプログラムが共に使う部分。古い表・新しい表・読み先の印"""
import os

from pyspark.sql import SparkSession

OLD = "hdfs:///shiosai/parquet/orders"          # 古い表。day=2026-09-01 のように、日ごとのフォルダーに分かれている
NEW = "shiosai.market.orders"                   # 新しい表（Iceberg）
POINTER = "hdfs:///shiosai/config/orders.source"       # 読み手が見る印。中身は old か new
CSV = "hdfs:///shiosai/orders"
COLUMNS = ("order_id long, user_id long, listing_id long, seller_id long, quantity int, item_amount long, "
           "shipping_fee long, tax long, total_amount long, status string, ordered_at timestamp, cancelled_at timestamp")


def session():
    """カタログ shiosai につないだ Spark。認証情報は、Secret から環境変数で受け取る"""
    c = "spark.sql.catalog.shiosai"
    settings = {
        c: "org.apache.iceberg.spark.SparkCatalog", f"{c}.type": "rest", f"{c}.uri": "http://polaris:8181/api/catalog",
        f"{c}.warehouse": "shiosai", f"{c}.scope": "PRINCIPAL_ROLE:ALL", f"{c}.credential": os.environ["POLARIS_CREDENTIAL"],
        f"{c}.header.X-Iceberg-Access-Delegation": "vended-credentials",
        "spark.sql.extensions": "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions",
        # 書く日のフォルダーだけを入れ替える（既定は、表の全体を消してから書く）
        "spark.sql.sources.partitionOverwriteMode": "dynamic",
    }
    builder = SparkSession.builder
    for key, value in settings.items():
        builder = builder.config(key, value)
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def old(spark):
    return spark.read.schema(COLUMNS + ", day date").parquet(OLD)


def new(spark):
    return spark.table(NEW)


def pointer(spark, last=None):
    """読み先の印を読む。書き換えの途中で読めないときは、前の値を使う"""
    try:
        return spark.read.text(POINTER).first()[0].strip()
    except Exception:
        if last is None:
            raise
        return last
