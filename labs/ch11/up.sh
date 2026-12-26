#!/usr/bin/env bash
# 第11章：DataNode を 1 台、書き込み中の利用者に知らせてから止め、いまの環境変数の版で起動し直す
#   DN1_VERSION=3.5.0 labs/ch11/up.sh dn1
set -euo pipefail
dfsadmin() { docker exec shiosai-client hdfs dfsadmin "$@" 2>/dev/null; }
dfsadmin -shutdownDatanode "$1:9867" upgrade >/dev/null
while dfsadmin -getDatanodeInfo "$1:9867" >/dev/null; do sleep 1; done   # 答えなくなるまで待つ
docker compose up -d --no-deps "$1" 2>/dev/null
until dfsadmin -getDatanodeInfo "$1:9867"; do sleep 1; done | tail -1
sleep 15   # NameNode に、ブロックの一覧を送り終えるのを待つ
