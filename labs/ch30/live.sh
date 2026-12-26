#!/usr/bin/env bash
# 第30章：1 日分の注文を、決めた速さで流しながら、表を読み続けて測る
#   live.sh <日付> <1 秒の件数> <方式>…
cd "$(dirname "$0")/../.." || exit 1
day=$1; rate=$2; shift 2
python3 labs/ch30/pace.py "$rate" < "data/out/medium/order_events/$day.jsonl" | labs/kafka/run.sh send.py admin sales-orders order_id | head -1 &
sleep 20
python3 labs/ch30/gw.py watch 100 "$@"
wait
