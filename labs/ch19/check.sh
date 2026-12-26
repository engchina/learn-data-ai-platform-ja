#!/usr/bin/env bash
# 第19章：クラスターの状態、clicks の件数、複製とゾーン、Prometheus が集めているかを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/.." && pwd); k() { kubectl --context kind-shiosai-a -n kafka "$@"; }
ok "$(k get kafka shiosai-kafka -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')" True "クラスターの準備"
got=$("$here/kafka/run.sh" kafka-get-offsets --topic clicks 2>/dev/null | awk -F: '{s += $3} END {print s}')
[ "${got:-0}" -ge 64184 ] && echo "OK  clicks の件数：$got" || { echo "NG  clicks の件数：$got（64184 以上のはず）"; ng=1; }
ok "$(python3 "$here/ch19/zones.py" | tail -1 | grep -oP '\d+$')" 0 "同じゾーンに重なる複製"
ok "$(python3 "$here/monitoring/ask.py" 'count(up{namespace="kafka"} == 1)' 2>/dev/null | tail -1)" 6 "Prometheus が集めている Kafka の Pod"
exit $ng
