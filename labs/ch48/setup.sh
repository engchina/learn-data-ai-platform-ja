#!/usr/bin/env bash
# データベースを建て、表と利用者を作り、サービスを動かす
set -e; here=$(dirname "$0")
k() { kubectl --context kind-shiosai-a -n rag "$@"; }
k apply -f "$here/db.yaml" >/dev/null; k rollout status statefulset/rag-db --timeout=5m | tail -1
password() { k get secret rag-db -o go-template="{{.data.$1 | base64decode}}"; }
"$here/db.sh" -v indexer="$(password indexer)" -v search="$(password search)" < "$here/schema.sql"
"$here/deploy.sh"
k apply -f "$here/rag.yaml" -f "$here/llm.yaml" >/dev/null
for d in search answer tools indexer; do k rollout status "deploy/$d" --timeout=10m | tail -1; done
