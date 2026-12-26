#!/usr/bin/env bash
# 第27章：最後に動かした、詰まったジョブで、整列しないチェックポイントが取れ続けていることを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
ok "$(kubectl --context kind-shiosai-a -n streaming get flinkdeployment view-history -o jsonpath='{.status.jobStatus.state}')" RUNNING "ジョブの状態"
line=$(python3 labs/ch27/watch.py history 1)
[[ $line = *整列しない* && $line != *FAILED* ]] && r=取れた || r=取れない
echo "    $line"; ok "$r" 取れた "整列しないチェックポイント"
exit $ng
