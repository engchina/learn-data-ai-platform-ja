#!/usr/bin/env bash
# 第39章：指標の定義、API の値と権限、Grafana の画面を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a "$@"; }
ok "$(labs/dataspec/ds.sh metrics | wc -l)" 3 "指標の定義"
ok "$(labs/dataspec/ds.sh metrics labs/ch39/bad/*.yaml | grep -c ^NG)" 3 "断った定義"
for pair in gmv:without_cancelled ordered_amount:all_total item_sales:items_only; do
  right=$(python3 -c "import json; print(f\"{json.load(open('data/out/medium/answers.json'))['gmv']['${pair#*:}']:,}\")")
  ok "$(python3 labs/metrics/get.py "/metrics/${pair%:*}/values" first=2026-09-01 last=2026-11-30 | tail -1 | tr -d ' ')" "$right" "API の ${pair%:*}（円）"
done
ok "$(k -n lakehouse exec -i deploy/metrics-api -- python - < labs/ch39/forbidden.py 2>/dev/null | grep -c 断られました)" 2 "API の利用者が読めない表"
grafana=/api/v1/namespaces/monitoring/services/grafana:3000/proxy/api
ok "$(k get --raw "$grafana/dashboards/uid/metrics" | grep -c yesoreyeram-infinity-datasource)" 1 "Grafana の画面「流通総額」"
exit $ng
