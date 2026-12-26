#!/usr/bin/env bash
# 第29章：ジョブ seller-sales を載せる
cd "$(dirname "$0")/.." || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
schema=$(python3 -c 'import json, sys; print(json.dumps(json.load(sys.stdin), separators=(",", ":")))' < kafka/schemas/orders-events.avsc)
# 読む側は、第28章の orders_events の宣言をそのまま使う
sql=$(sed -n '/^CREATE/,/^);/p' flink/orders-stream.sql | sed "s|@SCHEMA@|$schema|; s/flink-orders-stream/flink-seller-sales/"; cat ch29/sink.sql)
$K create configmap seller-sales-sql --dry-run=client -o yaml --from-literal=seller-sales.sql="$sql" | $K apply -f - >/dev/null
$K apply -f ch29/seller-sales.yaml
$K wait flinkdeployment/seller-sales --for=jsonpath='{.status.jobStatus.state}'=RUNNING --timeout=5m
