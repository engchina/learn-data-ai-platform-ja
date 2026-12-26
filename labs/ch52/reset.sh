#!/usr/bin/env bash
# 第52章：費用を計算するサービスと、試しに作ったものを消す
set -euo pipefail; cd "$(dirname "$0")/../.."
if [ "${1:-}" = --list ]; then
  echo "  名前空間 cost（費用を計算するサービス）と、その権限 shiosai-cost"; echo "  RustFS の利用者 cost と、ポリシー list-only"
  echo "  試しのトピックとジョブ clicks-cost、~/shiosai-cost"; echo "  Flink のジョブ orders-stream の CPU は、元の予約に戻す"; exit
fi
k() { kubectl --context kind-shiosai-a "$@"; }
k delete namespace cost --ignore-not-found
k delete clusterrole,clusterrolebinding shiosai-cost --ignore-not-found
uv run -q --python 3.12 --with botocore python labs/ch52/lister.py --drop
labs/ch52/catchup.sh clean
labs/ch52/resize.sh orders-stream 500m 1 >/dev/null
rm -rf ~/shiosai-cost
