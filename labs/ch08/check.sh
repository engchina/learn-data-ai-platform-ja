#!/usr/bin/env bash
# 第8章：3 台が動き、キューの割当てと使用の許可が決めたとおりかを確かめる
set -uo pipefail
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
q=$("$(dirname "$0")/queues.py")
ok "$(grep -oP 'NodeManager：\K\d+' <<<"$q")" 3 "動いている NodeManager"
ok "$(grep -oP 'batch +割当て +\K\d+' <<<"$q")" 50 "batch の割当て（%）"
ok "$(grep -oP 'analysis +割当て +\K\d+' <<<"$q")" 40 "analysis の割当て（%）"
acl=$(docker exec -e HADOOP_USER_NAME=batch shiosai-client mapred queue -showacls 2>/dev/null)
ok "$(grep root.batch <<<"$acl" | grep -c SUBMIT)" 1 "batch の利用者が batch を使える"
ok "$(grep root.analysis <<<"$acl" | grep -c SUBMIT)" 0 "batch の利用者が analysis を使える"
exit $ng
