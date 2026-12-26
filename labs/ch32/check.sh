#!/usr/bin/env bash
# 第32章：部品、権限、最初の DAG の結果、消えた Pod のログを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/../.." && pwd); k() { kubectl --context kind-shiosai-a -n airflow "$@"; }
ok "$("$here"/labs/airflow/af.sh version 2>/dev/null)" 3.4.1 "Airflow の版"
ok "$(k get deploy -o jsonpath='{range .items[?(@.status.readyReplicas)]}{.metadata.name}{"\n"}{end}' | wc -l)" 5 "動いている部品"
ok "$(for a in scheduler api-server dag-processor triggerer worker-kubernetes; do
  [ "$(k auth can-i create pods --as="system:serviceaccount:airflow:airflow-$a")" = yes ] && echo "$a"; done)" scheduler "Pod を作れる部品"
ok "$("$here"/labs/airflow/db.sh "SELECT state FROM dag_run WHERE dag_id = 'first_pods' ORDER BY id DESC LIMIT 1" -At)" success "first_pods の最後の実行"
ok "$(python3 "$here"/labs/airflow/api.py log first_pods summary)" "3 個のタスクが、3 個の Pod で動きました" "RustFS に残ったログ"
exit $ng
