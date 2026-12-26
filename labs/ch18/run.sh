#!/usr/bin/env bash
# 第18章のプログラムを、Kubernetes へ送る
#   labs/ch18/run.sh [-q キュー] <プログラム> [引数…]
queue=batch; [ "$1" = -q ] && { queue=$2; shift 2; }
program=$1; shift
for f in lake.py "$program"; do      # プログラムを、HDFS に置き直す
  docker exec -e HADOOP_USER_NAME=batch shiosai-client hdfs dfs -put -f "/labs/ch18/$f" /shiosai/jobs/ch18/ 2>/dev/null || exit 1
done
# カタログの認証情報は、Secret から環境変数で渡す。履歴に残る設定の一覧では、credential を伏せる
"$(dirname "$0")/../ch16/submit.sh" "$queue" --name "migrate-${program%.py}" \
  --conf spark.kubernetes.driver.secretKeyRef.POLARIS_CREDENTIAL=polaris-spark:credential \
  --conf spark.kubernetes.driverEnv.TZ=Asia/Tokyo --conf spark.kubernetes.driverEnv.AWS_REGION=us-east-1 --conf spark.executorEnv.AWS_REGION=us-east-1 \
  --conf 'spark.redaction.regex=(?i)secret|password|token|access[.]?key|credential' \
  --py-files hdfs:///shiosai/jobs/ch18/lake.py "hdfs:///shiosai/jobs/ch18/$program" "$@" | grep -v '^Files '
