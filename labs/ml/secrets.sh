#!/usr/bin/env bash
# 名前空間 ml と、その中で使う Secret を作る。すでにあれば、そのまま残す
set -e; cd "$(dirname "$0")/../.."
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
k get namespace ml >/dev/null 2>&1 || kubectl --context kind-shiosai-a create namespace ml
labs/lakehouse/copy-secret.sh rustfs-mlops ml          # RustFS の利用者 mlops のキー
if k get secret mlflow-db >/dev/null 2>&1; then echo "secret/mlflow-db：あります"; else
  p=$(openssl rand -hex 24)
  k create secret generic mlflow-db --from-env-file=/dev/stdin <<X
password=$p
uri=postgresql+psycopg2://mlflow:$p@mlflow-db:5432/mlflow
X
fi
