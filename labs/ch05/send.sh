#!/usr/bin/env bash
# 第5章：注文を 1 件ずつリーダーへ送る。返事が来なければ、同じ注文を送り直す
#   labs/ch05/send.sh <最初の番号> <件数> <待つミリ秒> [--key]
set -euo pipefail
cd "$(dirname "$0")"
exec java -cp target/shiosai-log.jar shiosai.log.Client http://localhost:15101 "$@"
