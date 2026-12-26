#!/usr/bin/env bash
# 第44章：学習ジョブ、Kubeflow Trainer、DAG の記録、登録したモデルを消す。--list は対象の表示だけ
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${1:-}" = --list ]; then
  echo "  名前空間 ml の学習ジョブと、ひな形 shiosai-torch、Airflow の権限"
  echo "  名前空間 kubeflow-system（Kubeflow Trainer と JobSet。CRD も）"
  echo "  DAG train_model の実行の記録とログ、MLflow に登録したモデル sold-next-7d"; exit
fi
k() { kubectl --context kind-shiosai-a "$@"; }
k -n ml exec -i deploy/mlflow -- python - < labs/ch44/forget.py 2>/dev/null || true
labs/airflow/af.sh dags delete train_model -y >/dev/null 2>&1 || true
k -n airflow exec deploy/airflow-triggerer -c triggerer -- rm -rf logs/dag_id=train_model
k -n airflow exec -i deploy/airflow-triggerer -c triggerer -- python - < labs/ch44/forget_logs.py >/dev/null 2>&1
k -n ml delete trainjob --all 2>/dev/null || true
k -n ml delete -f labs/ml/runtime.yaml -f labs/ml/airflow-access.yaml --ignore-not-found 2>/dev/null || true
helm uninstall kubeflow-trainer -n kubeflow-system --kube-context kind-shiosai-a 2>/dev/null || true
k delete crd --ignore-not-found {trainjobs,trainingruntimes,clustertrainingruntimes,optimizationjobs}.trainer.kubeflow.org jobsets.jobset.x-k8s.io
k delete namespace kubeflow-system --ignore-not-found
rm -f ~/shiosai-ml/features/{doubled,leaky}.parquet
echo "消しました"
