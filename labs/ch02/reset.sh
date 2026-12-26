#!/usr/bin/env bash
# 第2章：メモリーの上限を試した Pod を消す。クラスターは消さない。--list は対象の表示だけ
set -euo pipefail
if [ "${1:-}" = --list ]; then
  echo "  Pod memory-limit（クラスター shiosai-a）"
else
  kubectl --context kind-shiosai-a delete pod memory-limit --ignore-not-found
fi
