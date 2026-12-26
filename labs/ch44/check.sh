#!/usr/bin/env bash
# 第44章：手で頼んだ学習ジョブ、DAG の結果、登録した版を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
state() { labs/airflow/db.sh "SELECT state FROM task_instance WHERE dag_id = 'train_model' AND run_id = '$1' AND task_id = '$2'" -At; }
ok "$(k get trainjob by-hand -o jsonpath='{.status.conditions[?(@.type=="Complete")].status}')" True "学習ジョブ by-hand が終わった"
ok "$(state linear register) $(state small register)" "success success" "基準を満たした二つの登録"
ok "$(state short register) $(state leaky register)" "skipped skipped" "基準に届かない、または良すぎる二つの登録"
ok "$(state doubled train)" upstream_failed "行が重なったデータの学習"
ok "$(labs/ch44/registry.sh | awk 'NR > 1 { print $1 $3 }' | xargs)" "1linear 2small" "登録した版と、元の実行"
exit $ng
