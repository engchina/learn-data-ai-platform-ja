#!/usr/bin/env bash
# 第10章：遅いジョブを、同じ条件（エグゼキューター 3 つ、1 つにつき 3 コアと 1GB）で動かす
#   labs/ch10/run.sh <段階>
exec docker exec -e HADOOP_USER_NAME=batch shiosai-spark spark-submit --executor-memory 1g --executor-cores 3 \
  --conf spark.executor.extraJavaOptions=-Xlog:gc /labs/ch10/revisit.py "$1" 2>/dev/null
