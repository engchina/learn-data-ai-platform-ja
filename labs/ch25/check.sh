#!/usr/bin/env bash
# 第25章：オペレーター、ジョブ、結果を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
ok "$($K get deploy flink-kubernetes-operator -o jsonpath='{.status.readyReplicas}')" 1 "オペレーター"
ok "$($K get flinkdeployment clicks-per-minute -o jsonpath='{.status.jobStatus.state} {.spec.job.parallelism}')" "RUNNING 2" "ジョブの状態と並列度"
ok "$(labs/flink/result.sh | tail -1)" "1 分ごとに、クリックの数と人の数を比べて、すべて同じ" "結果"
exit $ng
