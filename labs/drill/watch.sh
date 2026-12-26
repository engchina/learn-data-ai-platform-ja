#!/usr/bin/env bash
# 第51章：呼び出しを待ち、鳴った時刻を記録する
#   watch.sh <回> <分>     注文の失敗と、画面の遅れも、1 分ごとに出す
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a"
ask() { python3 labs/monitoring/ask.py "$1" 2>/dev/null | tail -1 | awk '{print $NF}'; }
pages() { $K -n shop exec deploy/pager -- sh -c 'cat /tmp/pages.jsonl 2>/dev/null' 2>/dev/null | grep -c '"page", "status": "firing"'; }
before=$(pages)
printf '%-9s%-14s%-20s\n' 時刻 "注文／秒" "使う速さ（1 時間）"
for i in $(seq $(($2 * 4))); do
  [ $((i % 4)) = 1 ] && printf '%-9s%-18s%-20s\n' "$(date +%T)" "$(ask 'sum(rate(shiosai_orders_total[1m]))')" "$(ask 'slo:burn:1h{slo="freshness"}')"
  if [ "$(pages)" -gt "$before" ]; then
    labs/drill/log.sh "$1" 知らせ "$($K -n shop exec deploy/pager -- tail -1 /tmp/pages.jsonl | python3 -c 'import json, sys; d = json.load(sys.stdin); print(d["name"], d["summary"])')"; exit
  fi
  sleep 15
done
labs/drill/log.sh "$1" 記録 "$2 分たったが、呼び出しは鳴らなかった"
