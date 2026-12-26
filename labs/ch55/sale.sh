#!/usr/bin/env bash
# 第55章：売出しの日の負荷をかけ、いちばん混んでいるときに、受付のあるノードを一つ凍らせる
#   sale.sh <始めの秒数> <混む件数> <混む秒数> [--again]      --again は、客が送り直す。凍らせるノードは、前と同じ
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a"; low=$1 high=$2 long=$3
node=$(cat ~/.shiosai-55/node 2>/dev/null || $K -n shop get pod -l app=shop -o jsonpath='{.items[0].spec.nodeName}')
echo "$node" > ~/.shiosai-55/node
trap 'docker unpause "$node" >/dev/null 2>&1' EXIT
from=$(date +%s)
$K -n shop exec -i deploy/buyer -- python - $4 2:"$low" 8:"$low" $((high / 2)):"$low" $(for _ in $(seq $((long / 60))); do echo "$high:60"; done) 8:"$low" < labs/ch55/rush.py &
sleep $((low * 3 + 90))
docker pause "$node" >/dev/null; echo "$(date +%T)　受付のあるノードを一つ、凍らせました"
sleep 180
docker unpause "$node" >/dev/null; echo "$(date +%T)　ノードを戻しました"
wait %1; sleep 90
echo "--- 約束と比べる（$(($(date +%s) - from)) 秒の間）"
python3 labs/ch55/score.py $(($(date +%s) - from))
labs/kafka/run.sh labs/ch55/twice.py "$from"
