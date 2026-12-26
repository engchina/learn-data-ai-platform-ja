#!/usr/bin/env bash
# 第39章：指標の API と、その利用者を消す。--list は対象の表示だけ。Grafana の画面と、mart の表は残す
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${1:-}" = --list ]; then
  echo "  名前空間 lakehouse の metrics-api、Secret polaris-metrics"; echo "  Polaris の利用者 metrics、役割 mart-reader"; exit
fi
kubectl --context kind-shiosai-a delete -f labs/metrics/api.yaml -n lakehouse --ignore-not-found >/dev/null
kubectl --context kind-shiosai-a -n lakehouse delete secret polaris-metrics --ignore-not-found >/dev/null
python3 labs/metrics/grant.py --remove
echo "消しました"
