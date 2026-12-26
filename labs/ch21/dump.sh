#!/usr/bin/env bash
# 第21章：パーティションのファイルを、リーダーの中で開いて見る   dump.sh <トピック> <番号>
topic=$1 p=$2; here=$(dirname "$0")
leader=$("$here/state.sh" "$topic" | awk -v p="$p" '$1 == p { print $3 }')
kubectl --context kind-shiosai-a -n kafka exec "shiosai-kafka-broker-$leader" -c kafka -- bash -c '
  cd /var/lib/kafka/data-0/kafka-log'"$leader/$topic-$p"'
  dump="/opt/kafka/bin/kafka-dump-log.sh --files"
  echo "== ファイル（使っているバイト数）"; ls -s --block-size=1 | tail -n +2
  first=$(ls *.log | head -1)
  echo "== $first の、イベントのまとまり"
  $dump "$first" 2>/dev/null | grep ^baseOffset | head -5 |
    sed -E "s/.*baseOffset: ([0-9]+) lastOffset: ([0-9]+) count: ([0-9]+) baseSequence: ([0-9-]+).*producerId: ([0-9-]+) .*position: ([0-9]+) .*size: ([0-9]+) .*/offset \1〜\2（\3 件） 位置 \6 大きさ \7 送り手 \5 通し番号 \4〜/"
  echo "== はじめのイベント"
  $dump "$first" --print-data-log 2>/dev/null | grep -a -m1 "^|" | sed "s/ headerKeys.*key:/ key:/"
  echo "== ${first%.log}.index"
  $dump "${first%.log}.index" 2>/dev/null | grep ^offset | head -5
'
