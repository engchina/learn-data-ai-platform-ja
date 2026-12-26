#!/usr/bin/env bash
# 第13、14章：Python のジョブを、Iceberg の設定を足した Spark で動かす
#   labs/ch13/submit.sh labs/ch13/race.py [引数…]
docker exec -e HADOOP_USER_NAME=batch shiosai-spark /opt/spark/bin/spark-submit \
  --load-spark-defaults --properties-file /labs/hadoop/spark/iceberg.conf "/$1" "${@:2}" 2>/tmp/ch13-error ||
  { grep -E "Error|Exception" /tmp/ch13-error | head -3 | cut -c1-400; exit 1; }
