#!/usr/bin/env bash
# 第48章：名前空間 rag と、Kafka のトピック、利用者を消す。--list は対象の表示だけ
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${1:-}" = --list ]; then
  echo "  名前空間 rag（サービス、データベース、取得したモデル）"
  echo "  名前空間 kafka のトピック listings-changes と、利用者 listings-writer、listings-reader"; exit
fi
k() { kubectl --context kind-shiosai-a "$@"; }
k delete namespace rag --ignore-not-found
k delete -f labs/ch48/kafka.yaml --ignore-not-found
echo "消しました（イメージ shiosai-rag:1 と shiosai-rag-db:1 は残っています）"
