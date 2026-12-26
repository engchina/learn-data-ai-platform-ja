#!/usr/bin/env bash
# 第51章：前の訓練の呼び出しが、鳴り終わるまで待つ。quiet.sh <分>
cd "$(dirname "$0")/../.." || exit 1
for _ in $(seq $(($1 * 4 + 1))); do
  n=$(python3 labs/monitoring/ask.py 'count(ALERTS{alertstate="firing", severity="page"}) or vector(0)' | tail -1 | tr -d ' ')
  [ "$n" = 0 ] && { echo "$(date +%T)　鳴っている呼び出しは、ありません"; exit; }
  sleep 15
done
echo "$(date +%T)　まだ $n 件、鳴っています"; exit 1
