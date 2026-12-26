#!/usr/bin/env bash
# 第14章：形を変えた後も値が同じか、ファイルが片付いているか、残した版が読めるかを確かめる
set -uo pipefail
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
row=$("$(dirname "$0")/../ch13/sql.sh" "SELECT count(*), sum(total_amount), count(channel),
  (SELECT count(*) FROM lake.market.orders.files WHERE content = 1),
  (SELECT count(*) FROM lake.market.orders VERSION AS OF 'before_backfill') FROM lake.market.orders" | tail -1)
read -r a b c d e <<<"$row"
want=$(docker exec shiosai-client bash -c 'hdfs dfs -cat "/shiosai/orders/*.csv" 2>/dev/null' |
  awk -F, '$1 != "order_id" {n++; s += $9} END {printf "%d %d", n, s}')
ok "$a $b" "$want" "注文の件数と合計金額"; ok "$c" "$a" "channel を埋めた件数"; ok "$d" 0 "残っている削除ファイル"
ok "$e" "${want% *}" "タグ before_backfill の件数"
exit $ng
