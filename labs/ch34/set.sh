#!/usr/bin/env bash
# スケジューラーの設定を、環境変数で一時的に変えて、入れ替わるまで待つ
#   labs/ch34/set.sh AIRFLOW__CORE__PARALLELISM=32     変える
#   labs/ch34/set.sh AIRFLOW__CORE__PARALLELISM-       取り消す（元の設定に戻る）
k() { kubectl --context kind-shiosai-a -n airflow "$@"; }
k set env deploy/airflow-scheduler "$@" >/dev/null && k rollout status deploy/airflow-scheduler | tail -1
