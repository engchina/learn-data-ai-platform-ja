#!/usr/bin/env bash
# 第6章：HDFS のコンテナーと、データの入ったボリュームを消す。--list は対象の表示だけ
set -euo pipefail
cd "$(dirname "$0")"
if [ "${1:-}" = --list ]; then
  docker ps -a --filter label=com.docker.compose.project=shiosai-hdfs --format '  コンテナー {{.Names}}'
  docker volume ls --filter name=^shiosai-hdfs- --format '  ボリューム {{.Name}}'
  exit
fi
# 第7章から後で足した部品（nn2、jn、zk、dn4、YARN、Spark）のボリュームも消すため、第7章以降の構成で止める
unset COMPOSE_FILE COMPOSE_PROFILES
docker compose -f ../hadoop/compose.yaml --profile "*" down --volumes --remove-orphans
