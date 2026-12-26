#!/usr/bin/env bash
# DAG とオペレーターの単体テストを、クラスターと同じ部品の入ったイメージで動かす
set -e; cd "$(dirname "$0")"
docker build -q -t shiosai-airflow:test --target test . >/dev/null
docker run --rm --name shiosai-airflow-test -v "$PWD":/work:ro -v "$PWD/dags":/opt/airflow/dags:ro \
  -e AIRFLOW__CORE__LOAD_EXAMPLES=False -e PYTHONPATH=/work/plugins -e PYTHONDONTWRITEBYTECODE=1 -w /work --entrypoint bash shiosai-airflow:test -c '
  airflow db migrate >/dev/null 2>&1
  python -m pytest -p no:cacheprovider -W ignore "$@"' _ "${@:--q}"
