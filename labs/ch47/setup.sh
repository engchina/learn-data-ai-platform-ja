#!/usr/bin/env bash
# 第47章：割り当ての設定がなければ作り、サーバー ranker を建てる
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
labs/ml/deploy.sh
k get configmap ranker-rollout >/dev/null 2>&1 ||
  k create configmap ranker-rollout --from-file=labs/ch47/rollout.json
k apply -f labs/ml/ranker.yaml
k rollout status deploy/ranker --timeout=3m | tail -1
