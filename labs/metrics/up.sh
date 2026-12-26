#!/usr/bin/env bash
# 指標の API のイメージを作り、クラスターに載せる。指標の定義を変えたときも、これを動かす
set -e; cd "$(dirname "$0")/.."
dataspec/ds.sh metrics >/dev/null || { dataspec/ds.sh metrics; exit 1; }     # 誤りのある定義は、載せない
docker build -q -t shiosai-metrics-api:1 -f metrics/Dockerfile . >/dev/null
kind load docker-image shiosai-metrics-api:1 --name shiosai-a >/dev/null 2>&1
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
k apply -f metrics/api.yaml
k rollout restart deploy/metrics-api >/dev/null
k rollout status deploy/metrics-api --timeout=3m | tail -1
