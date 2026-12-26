#!/usr/bin/env bash
# airflow のコマンドを、クラスターの中で打つ。例：labs/airflow/af.sh dags list
exec kubectl --context kind-shiosai-a -n airflow exec deploy/airflow-dag-processor \
  -c dag-processor -- airflow "$@" 2> >(grep -vE 'Warning|warn|Defaulted' >&2)
