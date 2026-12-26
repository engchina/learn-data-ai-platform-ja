#!/usr/bin/env bash
# 第37章：仕様、単体テスト、作った表の合計、DAG の最後の実行を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
ok "$(labs/dataspec/ds.sh check | tail -1)" "OK  仕様 11 本" "仕様の検査"
ok "$(labs/dataspec/ds.sh test | grep -oE '[0-9]+ failed|passed')" passed "単体テスト"
ok "$(python3 labs/ch37/answers.py | grep -c '一致$')" 11 "合計が正解と一致したデータセット"
ok "$(labs/airflow/db.sh "SELECT state FROM dag_run WHERE dag_id = 'datasets' ORDER BY id DESC LIMIT 1" -At)" success "DAG の最後の実行"
ok "$(labs/airflow/db.sh "SELECT is_paused FROM dag WHERE dag_id = 'daily_gmv'" -At)" t "手で書いた daily_gmv は止めてある"
exit $ng
