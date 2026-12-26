#!/usr/bin/env bash
# DAG の動いている実行がなくなるまで待ち、状態ごとの数を表示する。例：labs/airflow/wait.sh first_pods
db() { "$(dirname "$0")/db.sh" "$1" -At -F '：'; }
until [ "$(db "SELECT count(*) FROM dag_run WHERE dag_id = '$1' AND state IN ('queued', 'running')")" = 0 ]; do sleep 2; done
db "SELECT state, count(*) FROM dag_run WHERE dag_id = '$1' GROUP BY 1 ORDER BY 1"
