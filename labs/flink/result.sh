#!/usr/bin/env bash
# 第25章：トピック clicks-per-minute を始めから読み、元のファイルと比べる
cd "$(dirname "$0")/../.." || exit 1
labs/kafka/run.sh kafka-console-consumer --topic clicks-per-minute --from-beginning --timeout-ms 8000 \
  --formatter-property print.key=true 2>/dev/null |
  python3 labs/flink/per_minute.py data/out/medium/clicks/2026-11-29.jsonl
