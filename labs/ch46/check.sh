#!/usr/bin/env bash
# 第46章：測った結果がそろっているか、費用の式が合うかを確かめる（GPU は使わない）
cd "$(dirname "$0")" || exit 1
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
for name in base short noprefix int8; do
  ok "$(python3 table.py $name-16 2>/dev/null | tail -1 | cut -d' ' -f1)" "$name" "同時 16 人の結果"
done
# 1 時間 36 円、毎秒 1,000 トークンなら、1 時間に 360 万トークンなので 10 円
ok "$(python3 -c 'from cost import per_million; print(per_million(36, 1000))')" 10.0 "費用の式（円）"
exit $ng
