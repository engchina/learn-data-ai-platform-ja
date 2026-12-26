#!/usr/bin/env bash
# 使う版の別名を付け替える：labs/ch47/promote.sh <版>
kubectl --context kind-shiosai-a -n ml exec -i deploy/mlflow -- python - "$1" < "$(dirname "$0")/promote.py" &&
  "$(dirname "$0")/../ch44/registry.sh"
