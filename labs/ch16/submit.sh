#!/usr/bin/env bash
# Spark のジョブを、Kubernetes のキューへ送る。終わるまで待ち、最後の状態と、ドライバーの出力を表示する
#   labs/ch16/submit.sh <キュー> [spark-submit の引数…] <プログラム> [引数…]
queue=$1; shift
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
k exec -i deploy/spark-client -- bash -c 'cat > /tmp/ch16.conf' < "$(dirname "$0")/spark.conf"
log=$(mktemp); trap 'rm -f "$log"' EXIT
k exec deploy/spark-client -- /opt/spark/bin/spark-submit --properties-file /tmp/ch16.conf \
  --conf "spark.kubernetes.driver.label.queue=root.$queue" --conf "spark.kubernetes.executor.label.queue=root.$queue" "$@" >"$log" 2>&1
driver=$(grep -oP 'pod name: \K\S+' "$log" | head -1)
[ -n "$driver" ] || { grep -m1 -E "Exception|Error" "$log"; exit 1; }
echo "$driver：$(k get pod "$driver" -o jsonpath='{.status.phase}')"
k logs "$driver" 2>/dev/null | grep -vE '^[0-9/: ]+(INFO|WARN|ERROR)|^WARNING|^Using|^\+|^[0-9]{2}/|^Picked|^Files '
