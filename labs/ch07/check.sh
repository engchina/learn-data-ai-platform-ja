#!/usr/bin/env bash
# 第7章：active と standby が 1 台ずつで、載せたデータが元のままかを確かめる
set -uo pipefail
hdfs() { docker exec shiosai-client hdfs "$@" 2>/dev/null; }
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
state=$(hdfs haadmin -getAllServiceState)
ok "$(grep -cw active <<<"$state")" 1 "active の NameNode"
ok "$(grep -cw standby <<<"$state")" 1 "standby の NameNode"
ok "$(hdfs dfsadmin -report | grep -oP 'Live datanodes \(\K\d+')" 3 "動いている DataNode"
ok "$(hdfs dfs -cat '/shiosai/orders/*.csv' | grep -vc ^order_id)" 1000000 "注文の件数"
exit $ng
