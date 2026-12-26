#!/usr/bin/env bash
# 二つのイメージを作り、kind のノードへ配る。初めは、部品の取得に数分かかる
set -e; cd "$(dirname "$0")"
docker build -q -t shiosai-rag:1 . >/dev/null
docker build -q -t shiosai-rag-db:1 -f db.Dockerfile . >/dev/null
kind load docker-image shiosai-rag:1 shiosai-rag-db:1 --name shiosai-a >/dev/null 2>&1
echo "イメージを配ったノード：$(kind get nodes --name shiosai-a | wc -l)"
