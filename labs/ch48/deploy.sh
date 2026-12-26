#!/usr/bin/env bash
# app/ のプログラムを ConfigMap の rag-code に載せる。動いているサービスがあれば、入れ替える
set -e; cd "$(dirname "$0")"
k() { kubectl --context kind-shiosai-a -n rag "$@"; }
k create configmap rag-code --from-file=app --dry-run=client -o yaml | k apply -f - >/dev/null
for d in $(k get deploy -l code=rag -o name); do
  k rollout restart "$d" >/dev/null; k rollout status "$d" --timeout=5m >/dev/null
done
echo 載せました
