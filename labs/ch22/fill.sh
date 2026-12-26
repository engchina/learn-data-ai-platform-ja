#!/usr/bin/env bash
# 第22章：本物のクリックの行から選んで、出せるだけの速さで流す
#   fill.sh <トピック> <件数> [送る側の設定…]
topic=$1 n=$2; shift 2
kubectl --context kind-shiosai-a -n kafka exec deploy/kafka-client -c cli -- bash -c '
  umask 077; conf=$(mktemp); trap "rm -f $conf" EXIT
  { echo security.protocol=SASL_PLAINTEXT; echo sasl.mechanism=SCRAM-SHA-512
    echo "sasl.jaas.config=$(cat /users/admin/sasl.jaas.config)"; } > "$conf"
  topic=$0 n=$1; shift
  /opt/kafka/bin/kafka-producer-perf-test.sh --topic "$topic" --num-records "$n" --throughput -1 \
    --payload-file /tmp/clicks.jsonl --command-config "$conf" \
    --bootstrap-server shiosai-kafka-kafka-bootstrap:9092 --command-property acks=all "$@" |
    tail -1 | cut -d, -f1' "$topic" "$n" "$@"
