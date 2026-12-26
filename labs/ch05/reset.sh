#!/usr/bin/env bash
# 第5章：複製ログの 3 ノードを消す。--list は対象の表示だけ
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = --list ]; then docker ps -a --filter name=^shiosai-log- --format '  コンテナー {{.Names}}'; exit; fi
docker compose down
