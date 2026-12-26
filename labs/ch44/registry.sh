#!/usr/bin/env bash
# 登録したモデルの版の表
kubectl --context kind-shiosai-a -n ml exec -i deploy/mlflow -- python - < "$(dirname "$0")/registry.py"
