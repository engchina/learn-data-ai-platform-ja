#!/usr/bin/env bash
# 第33章：権限、テスト、照合、片付けの回数を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/../.." && pwd); db() { "$here"/labs/airflow/db.sh "$1" -At; }
can() { kubectl --context kind-shiosai-a -n lakehouse auth can-i "$1" "$2" --as="system:serviceaccount:airflow:airflow-$3" 2>/dev/null; }
ok "$(can create pods worker-kubernetes) $(can create pods triggerer) $(can get secrets worker-kubernetes)" "yes no no" "Pod を作れるのはタスクだけ、Secret は読めない"
ok "$("$here"/labs/airflow/test.sh | grep -oE '[0-9]+ (passed|failed)' | xargs)" "15 passed" "単体テスト"
ok "$(python3 "$here"/labs/ch33/reconcile.py 2026-11-01 2026-11-30 | tail -1)" "件数か金額の合わない日：0" "照合"
ok "$(db "SELECT count(DISTINCT partition_key) FROM dag_run WHERE dag_id = 'daily_gmv' AND state = 'success' AND partition_key LIKE '2026-11-%'")" 30 "成功した日"
ok "$(db "SELECT string_agg(DISTINCT partition_key || ' ' || state, ',') FROM dag_run WHERE dag_id = 'daily_gmv_care'")" "2026-11 success" "片付けの実行"
exit $ng
