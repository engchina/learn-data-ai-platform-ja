#!/usr/bin/env bash
# 第28章：ジョブが動いていて、トピックと表の件数が合うことを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
ok "$(kubectl --context kind-shiosai-a -n streaming get flinkdeployment orders-stream -o jsonpath='{.status.jobStatus.state}')" RUNNING "ジョブの状態"
out=$(labs/ch28/reconcile.sh) && r=同じ || r=違う
echo "    $out" | head -1
ok "$r" 同じ "トピックと表"
exit $ng
