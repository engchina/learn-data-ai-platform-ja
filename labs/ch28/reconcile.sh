#!/usr/bin/env bash
# 第28章：トピック orders-events の件数と、表の行を比べる。欠けも重なりもなければ、正常に終わる
#   reconcile.sh [表の名前]
cd "$(dirname "$0")/../.." || exit 1
count() { labs/kafka/run.sh kafka-get-offsets --topic orders-events --time "$1" | awk -F: '{n += $3} END {print n}'; }
sent=$(($(count latest) - $(count earliest)))      # 30 日で消えた分は、数えない
read -r rows places events < <(labs/lakehouse/sql.sh "SELECT count(*), count(DISTINCT kafka_partition, kafka_offset),
  count(DISTINCT event_id) FROM market.${1:-orders_stream}" | tail -1)
echo "トピック $sent 件、表 $rows 行。欠け $((sent - places))、重なり $((rows - places))"
echo "（送る側が二度送ったイベント $((places - events)) 件は、二行のまま入っている）"
[ "$sent" = "$places" ] && [ "$rows" = "$places" ]
