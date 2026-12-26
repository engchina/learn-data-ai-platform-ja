#!/usr/bin/env bash
# 第50章：規則を作って Prometheus に渡し、知らせる係と、照合する係を建てる
set -eo pipefail
cd "$(dirname "$0")"
K="kubectl --context kind-shiosai-a"
$K -n kafka apply -f kafka.yaml
$K -n kafka wait kafkauser/gmv-audit --for=condition=Ready --timeout=2m >/dev/null
$K -n kafka get secret gmv-audit -o jsonpath='{.data.password}' | base64 -d |
  $K -n shop create secret generic gmv-audit --from-file=password=/dev/stdin --dry-run=client -o yaml | $K apply -f - >/dev/null
$K -n shop apply -f app.yaml
$K -n monitoring apply -f alertmanager.yaml
python3 rules.py | $K -n monitoring create configmap prometheus-rules --from-file=slo.yml=/dev/stdin --dry-run=client -o yaml |
  $K -n monitoring apply -f -
$K -n monitoring rollout restart deploy/prometheus >/dev/null
$K -n monitoring rollout status deploy/prometheus deploy/alertmanager --timeout=3m | grep -v Waiting
$K -n shop rollout status deploy/gmv-audit deploy/pager deploy/buyer --timeout=3m | grep -v Waiting
