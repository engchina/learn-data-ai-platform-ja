"""第12章：ディレクトリーの下の全部の文字を数え、ステージのタスクの数と時間を表示する。引数：置き場所…"""
import sys
import time

from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("read-all").getOrCreate()
for path in sys.argv[1:]:
    began = time.time()
    lines = spark.read.option("recursiveFileLookup", True).text(path)
    size = lines.select(F.sum(F.length("value"))).first()[0]
    print(f"{path}：{size:,} 文字、{lines.rdd.getNumPartitions():,} タスク、{time.time() - began:.1f} 秒", flush=True)
