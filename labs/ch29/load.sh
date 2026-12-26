#!/usr/bin/env bash
# 第29章：負荷用のトピック clicks-load へ、決めた速さで、決めた時間だけ送る。Kafka に付いてくる測定の道具を使う
#   load.sh <1 秒の件数> <秒>…  （組を並べると、順に続ける）
cd "$(dirname "$0")/../.." || exit 1
client() { kubectl --context kind-shiosai-a -n kafka exec -i deploy/kafka-client -c cli -- "$@"; }
# 送る中身は、演習データの 20 万行。ここから、でたらめに選んで送る
cat data/out/medium/clicks/2026-11-2[678].jsonl | head -200000 | client sh -c 'cat > /tmp/load.txt'
while [ $# -gt 0 ]; do
  echo "$(date +%T)　1 秒に $1 件、$2 秒"
  labs/kafka/run.sh kafka-producer-perf-test --topic clicks-load --num-records $(($1 * $2)) --throughput "$1" \
    --payload-file /tmp/load.txt --command-property compression.type=zstd linger.ms=20 batch.size=131072 2>/dev/null | tail -1 | cut -d, -f1-2
  shift 2
done
