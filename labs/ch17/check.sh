#!/usr/bin/env bash
# 第17章：収集先がすべて取れているか、画面が読み込まれたか、NameNode の系列が増え続けていないかを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/../monitoring" && pwd)
one() { python3 "$here/ask.py" "$1" 2>&1 | tail -1 | tr -d ', '; }
ok "$(one 'count(up{job!="pods"} == 1)')" 10 "取れている収集先"
ok "$(one 'count(up{job!="pods"} == 0) or vector(0)')" 0 "取れない収集先"
ok "$(one 'count(fs_namesystem_missing_blocks{hastate="active"})')" 1 "active の NameNode の系列"
ok "$(kubectl --context kind-shiosai-a get --raw /api/v1/namespaces/monitoring/services/grafana:3000/proxy/api/dashboards/uid/platform 2>/dev/null |
  python3 -c 'import json, sys; print(json.load(sys.stdin)["dashboard"]["title"])' 2>/dev/null)" "基盤の状態" "Grafana の画面"
exit $ng
