#!/usr/bin/env bash
# Airflow のメタデータの DB に、SQL で聞く（読むだけ）。例：labs/airflow/db.sh "SELECT ..."
exec kubectl --context kind-shiosai-a -n airflow exec -i airflow-db-0 -- \
  env PGOPTIONS='-c default_transaction_read_only=on -c timezone=Asia/Tokyo' \
  psql -U airflow -d airflow -P pager=off -P footer=off "${@:2}" -c "$1"
