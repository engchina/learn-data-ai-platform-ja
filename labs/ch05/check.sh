#!/usr/bin/env bash
# 第5章：3 台のログが同じ内容か、確定した行がそろっているかを確かめる
set -euo pipefail
cd "$(dirname "$0")"
a=$(curl -s localhost:15101/log | sha256sum); ng=0
for n in 2 3; do
  if [ "$(curl -s "localhost:1510$n/log" | sha256sum)" = "$a" ]; then echo "OK  shiosai-log-$n はリーダーと同じ内容です"
  else echo "NG  shiosai-log-$n がリーダーと違います"; ng=1; fi
done
[ "$(curl -s localhost:15101/log | wc -l)" -gt 0 ] || { echo "NG  ログが空です"; ng=1; }
exit $ng
