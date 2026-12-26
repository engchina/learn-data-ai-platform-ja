#!/usr/bin/env bash
# 学習と配信のプログラムを、一つの ConfigMap にして、クラスターに載せ直す
cd "$(dirname "$0")/.." || exit 1
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
files=$(ls ch42/features.{py,sql} ml/{model,store}.py ch4[347]/app/*.py 2>/dev/null)
k create configmap ml-code $(printf -- '--from-file=%s ' $files) --dry-run=client -o yaml |
  k apply --server-side --force-conflicts -f - | sed 's/ .*//'
# 動いている Pod に注釈を付けると、すぐに届く
stamp=$(date +%s)
for pod in $(k get pod -l ray.io/cluster=shiosai-ray -o name); do
  k annotate "$pod" shiosai/deployed="$stamp" --overwrite >/dev/null
done
echo "載せました"
