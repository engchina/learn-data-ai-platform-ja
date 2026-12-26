#!/usr/bin/env bash
# 第29章：店ごとの累計が、注文のイベントと同じ件数であることを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
ok "$(kubectl --context kind-shiosai-a -n streaming get flinkdeployment seller-sales -o jsonpath='{.status.jobStatus.state}')" RUNNING "ジョブの状態"
line=$(labs/kafka/run.sh labs/ch29/totals.py | head -1); echo "    $line"
[[ $line = *"（差 0）" ]] && r=同じ || r=違う
ok "$r" 同じ "イベントと累計"
exit $ng
