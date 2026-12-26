#!/usr/bin/env bash
# 第49章：この章で建てたものを消す。トレースとログの中身も消える
cd "$(dirname "$0")/../.." || exit 1
if [ "${1:-}" = --list ]; then
  echo "  名前空間 shop、Flink のジョブ gmv-live、トピック orders-live と gmv-live、利用者 shop と gmv-view"
  echo "  名前空間 monitoring の otel-collector、tempo、loki（中身も）"; exit
fi
K="kubectl --context kind-shiosai-a"
$K -n streaming delete flinkdeployment gmv-live --ignore-not-found --timeout=2m
$K -n streaming delete configmap gmv-live-sql --ignore-not-found
$K delete namespace shop --ignore-not-found
$K -n kafka delete -f labs/telemetry/kafka.yaml --ignore-not-found
$K delete -k labs/telemetry/stack --ignore-not-found
# Flink の権限から、この章の三つを外す
$K -n kafka get kafkauser flink -o json | python3 -c '
import json, sys
acls = json.load(sys.stdin)["spec"]["authorization"]["acls"]
keep = [a for a in acls if a["resource"]["name"] not in ("orders-live", "gmv-live", "flink-") or a["resource"]["type"] == "group"]
print(json.dumps({"spec": {"authorization": {"acls": keep}}}))' > /tmp/shiosai-acls.json
$K -n kafka patch kafkauser flink --type merge --patch-file /tmp/shiosai-acls.json; rm /tmp/shiosai-acls.json
sed -i 's/\[memory_limiter, metricstransform\/orders\]/[memory_limiter]/' labs/telemetry/stack/collector.yml
