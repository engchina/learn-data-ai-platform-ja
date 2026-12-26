#!/usr/bin/env bash
# 名前空間 rag に、データベースのパスワードと、Kafka の利用者の Secret を置く。あるものは作り直さない
set -e
k() { kubectl --context kind-shiosai-a "$@"; }
k create namespace rag --dry-run=client -o yaml | k apply -f -
k -n rag get secret rag-db >/dev/null 2>&1 ||
  k -n rag create secret generic rag-db --from-literal=postgres="$(openssl rand -hex 16)" \
    --from-literal=indexer="$(openssl rand -hex 16)" --from-literal=search="$(openssl rand -hex 16)"
for user in listings-writer listings-reader; do
  k -n kafka wait kafkauser/$user --for=condition=Ready --timeout=60s >/dev/null
  k -n kafka get secret $user -o json |
    python3 -c 'import json,sys; s=json.load(sys.stdin); print(json.dumps({"apiVersion":"v1","kind":"Secret","metadata":{"name":s["metadata"]["name"]},"data":{"password":s["data"]["password"]}}))' |
    k -n rag apply -f -
done
