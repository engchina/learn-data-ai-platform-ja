#!/usr/bin/env bash
# 第24章：拠点 A の Kafka を、丸ごと落とす・起こす
#   site-a.sh down    オペレーターを止め、ブローカーとコントローラーを、後始末をさせずに消す
#   site-a.sh up      オペレーターを起こし、そろうのを待つ
K="kubectl --context kind-shiosai-a -n kafka"
if [ "$1" = down ]; then
  $K scale deploy/strimzi-cluster-operator --replicas=0
  $K wait pod -l name=strimzi-cluster-operator --for=delete --timeout=60s >/dev/null
  $K delete pod -l strimzi.io/name=shiosai-kafka-kafka --grace-period=0 --force 2>/dev/null | wc -l
  echo "$(date +%T) 拠点 A の Kafka を落としました"
else
  $K scale deploy/strimzi-cluster-operator --replicas=1
  for p in controller-3 controller-4 controller-5 broker-0 broker-1 broker-2; do
    $K wait pod/shiosai-kafka-$p --for=create --timeout=3m >/dev/null && $K wait pod/shiosai-kafka-$p --for=condition=Ready --timeout=5m >/dev/null
  done
  echo "$(date +%T) 拠点 A の Kafka が戻りました"
fi
