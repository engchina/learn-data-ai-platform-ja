#!/usr/bin/env bash
# 第29章：注文を流しながら、zone-2 のノードを凍らせ、Flink が戻るまでの時間を測る。終わったら、必ず元に戻す
#   zone.sh <注文のファイル> <何行目から> <流し続ける秒数の目安>
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
trap 'docker unpause shiosai-a-worker2 >/dev/null 2>&1' EXIT
# 送る係は、一つのプログラムのまま動かし続ける。始めに一度だけ、スキーマを調べる
sed -n "$2,$(($2 + $3 - 1))p" "$1" | labs/kafka/run.sh orders.py send --every 1 & sending=$!
sleep 15
start=$(date +%s); say() { printf '%4d 秒　%s\n' $(($(date +%s) - start)) "$1"; }
docker pause shiosai-a-worker2 >/dev/null; say "zone-2 を止めた"
before=$($K get pods -l app=seller-sales -o name | sort)
noticed=; moved=
while kill -0 $sending 2>/dev/null; do
  sleep 2
  [ -z "$noticed" ] && kubectl --context kind-shiosai-a get node shiosai-a-worker2 --no-headers | grep -q NotReady && noticed=1 && say "Kubernetes が、ノードを NotReady にした"
  if [ -z "$moved" ] && $K get pods -l app=seller-sales,component=jobmanager --no-headers -o custom-columns=n:.metadata.name | grep -qvFf <(echo "$before" | sed 's|pod/||'); then
    moved=1; say "新しい JobManager の Pod ができた"
  fi
done
docker unpause shiosai-a-worker2 >/dev/null; back=$(date +%s); say "zone-2 を戻した"
sleep 40
labs/kafka/run.sh labs/ch29/totals.py gap $((($(date +%s) - start) / 60 + 1)) $start $back
