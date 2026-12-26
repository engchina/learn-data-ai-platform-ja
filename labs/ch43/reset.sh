#!/usr/bin/env bash
# 第43章：名前空間 ml（Ray、MLflow と、その記録）と、RustFS のバケット shiosai-ml の中身を消す。--list は対象の表示だけ
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${1:-}" = --list ]; then
  echo "  名前空間 ml のすべて（Ray、KubeRay のオペレーター、MLflow の記録。第44章と第47章のものも）"
  echo "  RustFS のバケット shiosai-ml の中身（学習データの写し、途中の状態、モデル）"; exit
fi
k() { kubectl --context kind-shiosai-a "$@"; }
k -n ml delete raycluster --all --ignore-not-found 2>/dev/null || true
helm uninstall kuberay-operator -n ml --kube-context kind-shiosai-a 2>/dev/null || true
uv run -q --python 3.12 --with boto3==1.45.8 labs/ml/clean.py
k delete namespace ml --ignore-not-found
echo "消しました"
