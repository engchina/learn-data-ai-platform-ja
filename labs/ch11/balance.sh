#!/usr/bin/env bash
# 第11章：均し終わるまで、バランサーを繰り返す
#   3.4.3 のバランサーは、2 周目に入ると「Metrics source ... already exists」で止まる（既知の不具合 HDFS-17673）。
#   1 周で動かした分は残るので、「The cluster is balanced」と出るまで呼び直す
for n in $(seq 1 20); do
  out=$(docker exec shiosai-client hdfs balancer -threshold 1 2>&1)
  moved=$(grep -oP 'moved in this iteration \K.*' <<<"$out" | tail -1)
  echo "$n 回目：${moved:-移すものはない}"
  grep -q "The cluster is balanced" <<<"$out" && { echo "均し終わりました"; exit; }
done
exit 1
