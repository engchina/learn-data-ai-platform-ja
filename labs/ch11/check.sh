#!/usr/bin/env bash
# 第11章：元の版と台数に戻り、データが欠けていないかを確かめる
set -uo pipefail
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
usage=$("$(dirname "$0")/usage.sh")
ok "$(grep -c 'In Service.*3.4.3' <<<"$usage")" 3 "3.4.3 で動いている DataNode"
fsck=$(docker exec shiosai-client hdfs fsck / 2>/dev/null)
ok "$(grep -oP 'Status: \K\w+' <<<"$fsck")" HEALTHY "HDFS 全体の状態"
ok "$(docker exec shiosai-client bash -c 'hdfs dfs -cat /shiosai/orders/*.csv 2>/dev/null | grep -vc ^order_id')" 1000000 "注文の件数"
exit $ng
