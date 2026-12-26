#!/usr/bin/env bash
# 第30章：この章で作ったものを、すべて消す
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
$K delete flinkdeployment three tiering --ignore-not-found --timeout=3m
$K get deploy gateway >/dev/null 2>&1 && python3 labs/ch30/gw.py "DROP DATABASE IF EXISTS paimon.market CASCADE" "DROP DATABASE IF EXISTS fluss.market CASCADE"
$K delete deploy/gateway --ignore-not-found
helm -n streaming uninstall fluss 2>/dev/null
$K delete -f labs/ch30/zookeeper.yaml --ignore-not-found
$K delete pvc -l app.kubernetes.io/name=fluss --ignore-not-found
$K delete secret three-catalogs --ignore-not-found
labs/lakehouse/sql.sh "$(printf 'DROP TABLE IF EXISTS market.%s PURGE;' orders_now orders_now_fixed orders_now_fluss)"
labs/kafka/run.sh kafka-topics --delete --if-exists --topic sales-orders
