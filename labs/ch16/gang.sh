#!/usr/bin/env bash
# 第16章：4 コアしかないキュー small に、4 コア要るジョブを 4 つ同時に送り、10 秒ごとに様子を見る
#   labs/ch16/gang.sh off    1 つずつ割り当てる（既定）
#   labs/ch16/gang.sh on     まとめて割り当てる
mode=$1; limit=${2:-120}; here=$(dirname "$0")
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
{ cat "$here/spark.conf"; [ "$mode" = on ] && cat "$here/gang.conf"; } | grep -v 'executor\.\(instances\|cores\|memory\) ' |
  k exec -i deploy/spark-client -- bash -c 'cat > /tmp/gang.conf'
for i in 1 2 3 4; do
  k exec deploy/spark-client -- /opt/spark/bin/spark-submit --properties-file /tmp/gang.conf --name "gang-$mode-$i" \
    --class org.apache.spark.examples.SparkPi --conf spark.kubernetes.submission.waitAppCompletion=false \
    --conf spark.executor.instances=3 --conf spark.executor.cores=1 --conf spark.executor.memory=1g \
    --conf spark.kubernetes.driver.label.lab="gang-$mode" --conf spark.kubernetes.executor.label.lab="gang-$mode" \
    --conf spark.kubernetes.driver.label.queue=root.small --conf spark.kubernetes.executor.label.queue=root.small \
    local:///opt/spark/examples/jars/spark-examples.jar 200 >/dev/null 2>&1 &
done; wait
count() { k get pods -l "lab=gang-$mode,spark-role=$1" --field-selector "status.phase=$2" -o name 2>/dev/null | wc -l; }
began=$SECONDS
while :; do
  done=$(count driver Succeeded)
  printf '%4d 秒　動いているドライバー %d、計算する係 %d、終わったジョブ %d\n' $((SECONDS - began)) "$(count driver Running)" "$(count executor Running)" "$done"
  [ "$done" = 4 ] || [ $((SECONDS - began)) -ge "$limit" ] && break
  sleep 10
done
