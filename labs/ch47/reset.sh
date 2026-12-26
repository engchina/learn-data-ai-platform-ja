#!/usr/bin/env bash
# 第47章：サーバー ranker と、実験の記録を消し、別名を第44章の終わりに戻す。--list は対象の表示だけ
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${1:-}" = --list ]; then
  echo "  名前空間 ml の ranker（Deployment、Service）と ConfigMap ranker-rollout"
  echo "  ~/shiosai-ml/experiment（訪問の記録）"
  echo "  モデル sold-next-7d の別名（版 1 を champion、版 2 を challenger に戻す。版は残す）"; exit
fi
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
k delete -f labs/ml/ranker.yaml --ignore-not-found
k delete configmap ranker-rollout --ignore-not-found
k exec -i deploy/mlflow -- python - 2>/dev/null <<'EOF' || true
import mlflow
client, name = mlflow.MlflowClient("http://localhost:5000"), "sold-next-7d"
client.set_registered_model_alias(name, "champion", "1")
client.set_registered_model_alias(name, "challenger", "2")
client.delete_registered_model_alias(name, "previous")
EOF
rm -rf ~/shiosai-ml/experiment
echo "消しました"
