#!/usr/bin/env bash
# 第52章：費用の計算と、試したものを元に戻したことを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a"
ask() { python3 labs/monitoring/ask.py "$@" | tail -1 | tr -d ' ,'; }
whole=$($K -n cost exec deploy/cost -- python -c '
import json, sys
sys.path.insert(0, "/app"); import collect, cost
machine = collect.pods()[0]; rows = json.loads(cost.LAST.read_text())
print(round(sum(r[3] for r in rows if r[2] == "計算") - cost.compute(machine["cpu"], machine["memory"])))')
ok "$whole" 0 "割り振った計算の費用と、計算機の費用の差（円）"
ok "$(ask 'count(count by (team) (cost_month_yen{team=~"空き|共通|持ち主がない"}))')" 3 "割り振れない分の種類"
ok "$(for c in jobmanager taskmanager; do $K -n streaming get pod -l app=orders-stream,component=$c -o jsonpath='{.items[0].spec.containers[0].resources.requests.cpu} '; done | xargs)" "500m 1" "orders-stream の CPU の予約"
ok "$(labs/kafka/run.sh kafka-topics --list | grep -c '^clicks-cost')" 0 "残った試しのトピック"
ok "$(grep -c 'lineage=True' labs/airflow/dags/datasets.py)" 1 "DAG datasets の形（検査と関係の知らせ）"
exit $ng
