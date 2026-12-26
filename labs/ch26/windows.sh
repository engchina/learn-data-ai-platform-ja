#!/usr/bin/env bash
# 第26章：待つ時間を変えて、ウィンドウの結果を元のファイルと比べる
#   windows.sh <待つ秒>…
cd "$(dirname "$0")/../.." || exit 1
for wait in "$@"; do
  labs/ch26/run.sh windows "$wait"
  labs/kafka/run.sh kafka-console-consumer --topic clicks-windows --from-beginning --timeout-ms 8000 2>/dev/null |
    python3 labs/ch26/compare.py data/out/medium/clicks/2026-11-29.jsonl
done
