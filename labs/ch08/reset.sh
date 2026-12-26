#!/usr/bin/env bash
# 第8章：キューを一つの状態に戻す（HDFS とデータは残す）
set -euo pipefail
export COMPOSE_FILE=labs/hadoop/compose.yaml
cp labs/hadoop/conf/*.xml labs/hadoop/conf-rm/
docker compose --profile yarn restart rm nm1 nm2 nm3
