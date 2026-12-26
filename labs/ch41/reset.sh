#!/usr/bin/env bash
# 第41章：Trino、OPA、監査の記録を消す。--list は対象の表示だけ。表と、ほかの利用者は変えない
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${1:-}" = --list ]; then
  echo "  名前空間 lakehouse の trino、Secret の trino・trino-ca・trino-users・polaris-trino"
  echo "  名前空間 governance（OPA と、監査の記録のすべて）"; echo "  Polaris の利用者 trino、役割 trino-reader"; exit
fi
k() { kubectl --context kind-shiosai-a "$@"; }
k -n lakehouse delete -f labs/governance/trino.yaml --ignore-not-found >/dev/null
k -n lakehouse delete secret trino trino-ca trino-users polaris-trino --ignore-not-found >/dev/null
k delete namespace governance --ignore-not-found
python3 labs/governance/grant.py --remove
echo "消しました"
