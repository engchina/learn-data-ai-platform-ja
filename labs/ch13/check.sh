#!/usr/bin/env bash
# 第13章：表 orders の件数、合計、区画の数、10月14日の状態を、CSV から数えた値と照らす
set -uo pipefail
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
row=$("$(dirname "$0")/sql.sh" "SELECT count(*), sum(total_amount), count(DISTINCT CAST(ordered_at AS DATE)),
  count_if(status = 'cancelled' AND CAST(ordered_at AS DATE) = DATE '2026-10-14') FROM lake.market.orders" | tail -1)
want=$(docker exec shiosai-client bash -c 'hdfs dfs -cat "/shiosai/orders/*.csv" 2>/dev/null' |
  awk -F, '$1 != "order_id" {n++; s += $9; d[substr($11, 1, 10)]; if ($10 == "cancelled" && $11 ~ /^2026-10-14/) c++} END {printf "%d %d %d %d", n, s, length(d), c}')
read -r a b c d <<<"$row"; read -r e f g h <<<"$want"
ok "$a" "$e" "注文の件数"; ok "$b" "$f" "合計金額"; ok "$c" "$g" "日の数"; ok "$d" "$h" "10月14日の取消し"
exit $ng
