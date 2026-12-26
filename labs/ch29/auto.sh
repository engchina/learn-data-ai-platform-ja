#!/usr/bin/env bash
# 第29章：第25章の SQL を、増減を任せる設定で、負荷用のトピックに向けて動かす（ジョブ clicks-auto）
cd "$(dirname "$0")/.." || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
$K create configmap clicks-auto-sql --dry-run=client -o yaml \
  --from-literal=clicks-auto.sql="$(sed "s/'clicks'/'clicks-load'/; s/'clicks-per-minute'/'clicks-load-per-minute'/; s/flink-clicks-per-minute/flink-clicks-auto/; s/earliest-offset/latest-offset/" flink/clicks-per-minute.sql)" | $K apply -f - >/dev/null
sed -e 's/clicks-per-minute/clicks-auto/g; s/numberOfTaskSlots: "2"/numberOfTaskSlots: "1"/' \
  -e '/^  flinkConfiguration:/r ch29/autoscaler.yaml' flink/clicks-per-minute.yaml | $K apply -f -
$K wait flinkdeployment/clicks-auto --for=jsonpath='{.status.jobStatus.state}'=RUNNING --timeout=5m
