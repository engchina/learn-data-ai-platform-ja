#!/usr/bin/env bash
# 第18章：毎晩の照合。食い違いがあれば、読み先の印を古い表に戻す
#   labs/ch18/guard.sh [はじめの日] [終わりの日]
result=$("$(dirname "$0")/run.sh" verify.py "$@"); echo "$result"
if ! grep -q '^OK' <<<"$result"; then      # 照合そのものが失敗したときも、戻す側に倒す
  docker exec -e HADOOP_USER_NAME=batch shiosai-client bash -c '
    echo old | hdfs dfs -put -f - /shiosai/config/orders.source'
  echo "戻しました：読み先は $(docker exec shiosai-client hdfs dfs -cat /shiosai/config/orders.source)"
  exit 1
fi
