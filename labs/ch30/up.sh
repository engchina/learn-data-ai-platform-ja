#!/usr/bin/env bash
# 第30章：イメージを作って載せ、Fluss と、試しの Flink を建てる
set -euo pipefail
cd "$(dirname "$0")/../.."
K="kubectl --context kind-shiosai-a -n streaming"
docker build -q -t shiosai-fluss:1.0.0 labs/ch30/server >/dev/null
for t in three tiering; do docker build -q --target $t -t shiosai-flink-$t:2.2.2 labs/ch30 >/dev/null; done
kind load docker-image shiosai-fluss:1.0.0 shiosai-flink-three:2.2.2 shiosai-flink-tiering:2.2.2 zookeeper:3.9.7-jre-17 --name shiosai-a >/dev/null 2>&1
labs/ch30/catalogs.sh
$K apply -f labs/ch30/zookeeper.yaml
helm repo add fluss https://downloads.apache.org/fluss/helm-chart >/dev/null
helm upgrade --install fluss fluss/fluss --version 1.0.0 -n streaming -f labs/ch30/fluss.yaml --wait --timeout 5m | grep -E "^(NAME|STATUS)"
$K apply -f labs/ch30/session.yaml
$K rollout status deploy/gateway --timeout=3m | tail -1
