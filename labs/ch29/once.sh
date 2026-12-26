#!/usr/bin/env bash
# 第29章：累計を、トランザクションで書くように変え、いまの宣言のまま、トピックの先頭から数え直す
cd "$(dirname "$0")" || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
sql=$($K get configmap seller-sales-sql -o jsonpath='{.data.seller-sales\.sql}' | python3 -c '
import sys
t = sys.stdin.read()
if "sink.delivery-guarantee" not in t:
    t = t.replace("  '"'topic' = 'sales-by-seller'"',\n", "  '"'topic' = 'sales-by-seller'"',\n" + open("once.sql").read())
print(t)')
$K get flinkdeployment seller-sales -o json | python3 -c '
import json, sys
d = json.load(sys.stdin)
print(json.dumps({k: d[k] for k in ("apiVersion", "kind", "spec")} | {"metadata": {"name": "seller-sales"}}))' > /tmp/seller-sales.json
$K delete flinkdeployment seller-sales --timeout=3m
$K create configmap seller-sales-sql --dry-run=client -o yaml --from-literal=seller-sales.sql="$sql" | $K apply -f -
$K create -f /tmp/seller-sales.json
$K wait flinkdeployment/seller-sales --for=jsonpath='{.status.jobStatus.state}'=RUNNING --timeout=5m
