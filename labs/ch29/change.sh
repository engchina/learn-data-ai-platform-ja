#!/usr/bin/env bash
# 第29章：ジョブ seller-sales の宣言を変え、新しいジョブが動くまで待つ。動かなければ、理由を出す
#   change.sh image <イメージ>        版を替える
cd "$(dirname "$0")" || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
get() { $K get flinkdeployment/seller-sales -o jsonpath="$1"; }
$K patch flinkdeployment/seller-sales --type merge -p "{\"spec\": {\"$1\": \"$2\"}}" >/dev/null
want=$(get '{.metadata.generation}'); start=$(date +%s)
while :; do
  sleep 1; state=$(get '{.status.jobStatus.state}'); passed=$(($(date +%s) - start))
  now=$(get '{.metadata.generation}/{.status.observedGeneration}/{.status.reconciliationStatus.state}')
  image=$($K get deploy/seller-sales -o jsonpath='{.spec.template.spec.containers[0].image}' 2>/dev/null)
  if [ "$state" = RUNNING ] && [ "$image" = "$2" ]; then echo "$2：$passed 秒で動きました"; exit; fi
  if [ $passed -gt 150 ]; then echo "$2：$passed 秒たっても動きません（状態 $state）"; break; fi
done
# 理由は、はじめの失敗の、いちばん奥にある原因
$K logs deploy/seller-sales | awk '/^Caused by/ {why = $0} /^[0-9]/ && why {print why; exit}' | fold -w 76
