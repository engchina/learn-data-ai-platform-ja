#!/usr/bin/env bash
# DAG train_model を一回動かし、終わったら結果を表示する
#   labs/ch44/run.sh <実行の名前> <条件の JSON> [表示するタスク…]
cd "$(dirname "$0")/../.." || exit 1
labs/airflow/af.sh dags trigger train_model --run-id "$1" --conf "$2" >/dev/null || exit 1
labs/airflow/wait.sh train_model >/dev/null
python3 labs/ch44/log.py "$1" "${@:3}"
