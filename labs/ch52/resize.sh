#!/usr/bin/env bash
# 動いている Flink のジョブの CPU の予約を、止めずに変える：resize.sh <ジョブ> <JobManager の CPU> <TaskManager の CPU>
# CPU の上限も、同じ値にする（予約と上限が同じ Pod は、同じまましか変えられない）
set -euo pipefail
k() { kubectl --context kind-shiosai-a -n streaming "$@"; }
change() {
  for pod in $(k get pod -l "app=$1,component=$2" -o name); do
    k patch "$pod" --subresource resize -p "{\"spec\": {\"containers\": [{\"name\": \"flink-main-container\",
      \"resources\": {\"requests\": {\"cpu\": \"$3\"}, \"limits\": {\"cpu\": \"$3\"}}}]}}" >/dev/null
  done
}
change "$1" jobmanager "$2"; change "$1" taskmanager "$3"; sleep 10
k get pod -l "app=$1" -o custom-columns='POD:.metadata.name,CPU:.status.containerStatuses[0].resources.requests.cpu,LIMIT:.status.containerStatuses[0].resources.limits.cpu,RESTARTS:.status.containerStatuses[0].restartCount'
