#!/usr/bin/env bash
# 第49章：注文の受付、流通総額のジョブ、表示を建てる
set -e
cd "$(dirname "$0")"
K="kubectl --context kind-shiosai-a"
docker build -q -t shiosai-shop:1 . >/dev/null
mvn -q -B -f flink/pom.xml package 2>&1 | grep ERROR || true
docker build -q -t shiosai-gmv:1 flink >/dev/null
kind load docker-image shiosai-shop:1 shiosai-gmv:1 --name "${CLUSTER:-shiosai-a}" 2>&1 | grep -v "already present" | grep -i error || true
echo "イメージ shiosai-shop:1 と shiosai-gmv:1 を配りました"
$K apply -n kafka -f kafka.yaml
$K -n kafka wait kafkatopic/orders-live kafkatopic/gmv-live kafkauser/shop kafkauser/gmv-view --for=condition=Ready --timeout=2m >/dev/null
# Flink に、二つのトピックと、トランザクションの権限を足す
if ! $K -n kafka get kafkauser flink -o yaml | grep -q "name: orders-live"; then
  $K -n kafka patch kafkauser flink --type json -p '[
    {"op": "add", "path": "/spec/authorization/acls/-", "value": {"operations": ["Describe", "Read"],
      "resource": {"type": "topic", "name": "orders-live", "patternType": "literal"}}},
    {"op": "add", "path": "/spec/authorization/acls/-", "value": {"operations": ["Describe", "Write"],
      "resource": {"type": "topic", "name": "gmv-live", "patternType": "literal"}}},
    {"op": "add", "path": "/spec/authorization/acls/-", "value": {"operations": ["Describe", "Write"],
      "resource": {"type": "transactionalId", "name": "flink-", "patternType": "prefix"}}}]'
fi
$K get namespace shop >/dev/null 2>&1 || $K create namespace shop
for u in shop gmv-view; do      # パスワードの Secret を、使う側の名前空間へ写す
  $K -n kafka get secret $u -o jsonpath='{.data.password}' | base64 -d |
    $K -n shop create secret generic $u --from-file=password=/dev/stdin --dry-run=client -o yaml | $K apply -f - >/dev/null
done
$K -n shop apply -f shop.yaml
$K -n shop rollout status deploy/shop deploy/gmv-view --timeout=3m
flink/apply.sh exactly-once
