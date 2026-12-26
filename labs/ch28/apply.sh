#!/usr/bin/env bash
# 第28章：ジョブ orders-stream を載せる
#   apply.sh                       表 market.orders_stream へ、10 秒ごとに書く
#   apply.sh trial <秒> <表の名前>   試しのジョブ orders-trial で、別の表へ、決めた秒ごとに書く（あれば、消して作り直す）
cd "$(dirname "$0")/.." || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
name=orders-stream; table=orders_stream; change=()
if [ "$1" = trial ]; then
  name=orders-trial; table=$3
  $K delete flinkdeployment/$name --ignore-not-found --timeout=2m >/dev/null
  $K wait pod -l app=$name --for=delete --timeout=2m >/dev/null 2>&1
  change=(-e "s/checkpointing.interval: 10s/checkpointing.interval: ${2}s/" -e "s/orders-stream/$name/g")
fi
# 読む形は、登録所に置いたものと同じファイルから入れる
schema=$(python3 -c 'import json, sys; print(json.dumps(json.load(sys.stdin), separators=(",", ":")))' < kafka/schemas/orders-events.avsc)
sql=$(sed -e "s|@SCHEMA@|$schema|; s/@TABLE@/$table/; s/flink-orders-stream/flink-$name/; s/'orders-stream'/'$name'/" flink/orders-stream.sql)
[ "$1" = trial ] && sql=${sql/earliest-offset/latest-offset}
$K create configmap $name-sql --dry-run=client -o yaml --from-literal=$name.sql="$sql" | $K apply -f - >/dev/null
sed -e '' "${change[@]}" flink/orders-stream.yaml | $K apply -f -
$K wait flinkdeployment/$name --for=jsonpath='{.status.jobStatus.state}'=RUNNING --timeout=5m
