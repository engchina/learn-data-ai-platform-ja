#!/usr/bin/env bash
# 第23章：足して減らした後の shiosai-kafka と、版を上げた shiosai-next を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/.." && pwd); run=$here/kafka/run.sh; K="kubectl --context kind-shiosai-a -n kafka"
ok "$("$here/ch23/spread.sh" | wc -l)" 3 "複製を持つブローカー"
ok "$("$run" kafka-topics --describe --under-replicated-partitions 2>/dev/null | grep -c Partition:)" 0 "複製が足りないパーティション"
ok "$($K get kafka shiosai-next -o jsonpath='{.status.kafkaVersion} {.status.kafkaMetadataVersion}')" "4.4.0 4.4-IV2" "shiosai-next の版"
ok "$($K get pods -l strimzi.io/pool-name=both -o jsonpath='{range .items[*]}{.status.containerStatuses[0].ready} {end}')" "true true true " "shiosai-next の Pod"
exit $ng
