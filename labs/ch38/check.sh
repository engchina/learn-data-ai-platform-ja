#!/usr/bin/env bash
# 第38章：見つけた重なり、まとめた DAG、作った表の合計を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
labs/dataspec/ds.sh overlap | python3 labs/ch38/answers.py >/dev/null; ok $? 0 "埋め込んだ重複との違い"
ok "$(labs/dataspec/ds.sh check labs/ch38/bad/*.yaml | grep -c 循環しています)" 1 "断った循環"
run=$(labs/airflow/db.sh "SELECT id FROM dag_run WHERE dag_id = 'datasets' ORDER BY id DESC LIMIT 1" -At)
ok "$(labs/airflow/db.sh "SELECT count(*) FROM task_instance t JOIN dag_run r USING (dag_id, run_id)
  WHERE r.id = $run AND t.state = 'success'" -At)" 3 "最後の実行で成功したジョブ"
ok "$(python3 labs/ch37/answers.py | grep -c '一致$')" 11 "合計が正解と一致したデータセット"
ok "$(labs/lakehouse/sql.sh "SELECT count(*) FROM mart.shared_day_category" | tail -1)" 728 "中間データの行"
exit $ng
