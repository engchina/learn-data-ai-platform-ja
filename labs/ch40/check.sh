#!/usr/bin/env bash
# 第40章：公開した注文、集まった関係から求めた範囲、やり直した後の合計を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
right() { python3 -c "import json; print($1)"; }
impact() { python3 labs/lineage/impact.py market.orders "$@" --names | tr , '\n' | sort; }
ok "$(right "sum('checks' in p for p in json.load(open('labs/airflow/jobs/datasets.json')).values())")" 12 "検査のあるデータセット"
file=data/out/medium/orders/2026-10-14.csv
ok "$(labs/lakehouse/sql.sh "SELECT count(*), sum(total_amount) FROM market.orders WHERE day = '2026-10-14'" | tail -1 | xargs)" \
  "$(awk -F, 'NR > 1 { s += $9 } END { printf "%d %d", NR - 1, s }' $file)" "10 月 14 日の注文の行と金額"
want=$(right "'\n'.join(sorted(json.load(open('data/out/medium/answers.json'))['broken_day']['affected_datasets']))")
[ "$(impact | grep -v ^shared_)" = "$want" ]; ok "$?" 0 "行が誤ったときの範囲と、正解との違い"
ok "$(impact shipping_fee total_amount | wc -l)" 5 "送料と合計が誤ったときのデータセット"
ok "$(labs/airflow/db.sh "SELECT state FROM dag_run WHERE dag_id = 'redo' ORDER BY id DESC LIMIT 1" -At)" success "最後のやり直し"
ok "$(python3 labs/ch37/answers.py | grep -c '一致$')" 11 "合計が正解と一致したデータセット"
exit $ng
