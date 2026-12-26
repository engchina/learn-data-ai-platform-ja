#!/usr/bin/env bash
# MLflow に残った実行の表：labs/ml/runs.sh [名前…]
kubectl --context kind-shiosai-a -n ml exec -i deploy/mlflow -- python - "$@" < "$(dirname "$0")/runs.py"
