#!/usr/bin/env bash
# 分析担当の受け箱へ、ファイルを送る（演習用のまね。outbox/ に写すだけ）
#   SEND_TOKEN=<トークン> ./send.sh <ファイル>
#   ./send.sh --token <トークン> <ファイル>
set -euo pipefail
if [ "$1" = --token ]; then SEND_TOKEN=$2; shift 2; fi
: "${SEND_TOKEN:?トークンがありません}"
box=$(dirname "$0")/outbox
mkdir -p "$box"
cp "$1" "$box/"
