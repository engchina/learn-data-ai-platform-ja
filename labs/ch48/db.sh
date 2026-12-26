#!/usr/bin/env bash
# rag-db の psql を、管理者で動かす：labs/ch48/db.sh [psql の引数…] < SQL
kubectl --context kind-shiosai-a -n rag exec -i rag-db-0 -- psql -qX -U postgres -v ON_ERROR_STOP=1 "$@"
