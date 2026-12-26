#!/usr/bin/env bash
# 第23章：shiosai-next の、動いている版と、記録の書き方の版を表示する
K="kubectl --context kind-shiosai-a -n kafka"
for i in 0 1 2; do
  $K exec shiosai-next-both-$i -c kafka -- bash -c \
    'echo "$HOSTNAME：$(ls libs | grep -oP "^kafka-clients-\K[\d.]+(?=\.jar)")"'
done
$K exec shiosai-next-both-0 -c kafka -- bin/kafka-features.sh --bootstrap-server localhost:9092 describe |
  grep -oP 'metadata.version.*FinalizedVersionLevel: \K\S+' | sed 's/^/metadata.version：/'
