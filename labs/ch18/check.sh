#!/usr/bin/env bash
# 第18章：読み先が新しい表で、二つの表が全部の日で合い、行数と合計が CSV と同じかを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")" && pwd)
ok "$(docker exec shiosai-client hdfs dfs -cat /shiosai/config/orders.source 2>/dev/null)" new "読み先"
want=$(docker exec shiosai-client bash -c 'hdfs dfs -cat "/shiosai/orders/*.csv" 2>/dev/null' | awk -F, '$1 != "order_id" {n++; s += $9} END {printf "%d %d", n, s}')
result=$("$here/run.sh" verify.py | tail -1 | tr -d ,)
ok "$(grep -oP '食い違い \K\d+' <<<"$result")" 0 "二つの表が食い違う日"
ok "$(sed -E 's/.*新しい ([0-9]+) 行 ([0-9]+) 円.*/\1 \2/' <<<"$result")" "$want" "新しい表の行数と合計（円）"
exit $ng
