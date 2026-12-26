#!/usr/bin/env bash
# たまったクリックを読み終えるまでの時間を測る。第25章の SQL を、試し用のトピックとジョブ clicks-cost で動かす
#   catchup.sh fill                      91 日分のクリックを、試し用のトピックに送る
#   catchup.sh run <CPU の予約> <上限の倍率>   はじめから読ませ、かかった時間を出す。ジョブは消す
#   catchup.sh clean                     トピックとジョブを消す
set -euo pipefail; cd "$(dirname "$0")/../.."
name=clicks-cost
k() { kubectl --context kind-shiosai-a -n streaming "$@"; }
drop() {
  k delete flinkdeployment/$name configmap/$name-sql --ignore-not-found --timeout=3m >/dev/null
  k wait pod -l app=$name --for=delete --timeout=2m >/dev/null 2>&1 || true
}
case "$1" in
fill)
  for t in $name $name-per-minute; do
    labs/kafka/run.sh kafka-topics --create --if-not-exists --topic $t --partitions 6 --replication-factor 3
  done
  cat data/out/medium/clicks/*.jsonl |
    labs/kafka/run.sh send.py admin $name event_id -c compression.type=zstd | head -1 ;;
run)
  drop
  k create configmap $name-sql --from-literal=$name.sql="$(sed -e "s/'clicks'/'$name'/; s/'clicks-per-minute'/'$name-per-minute'/" \
    -e "s/flink-clicks-per-minute/flink-$name/" labs/flink/clicks-per-minute.sql)" >/dev/null
  sed -e "s/clicks-per-minute/$name/g" -e "s/{cpu: 1, memory: 2048m}/{cpu: $2, memory: 2048m}/" \
    -e "s/^  flinkConfiguration:/&\n    kubernetes.taskmanager.cpu.limit-factor: \"$3\"/" labs/flink/clicks-per-minute.yaml | k apply -f - >/dev/null
  k wait flinkdeployment/$name --for=jsonpath='{.status.jobStatus.state}'=RUNNING --timeout=10m >/dev/null
  pod=$(k get pod -l app=$name,component=taskmanager -o name | head -1)
  k get "$pod" -o jsonpath='予約 {.spec.containers[0].resources.requests.cpu}、上限 {.spec.containers[0].resources.limits.cpu}：'
  python3 labs/flink/job.py $name done "$(cat data/out/medium/clicks/*.jsonl | wc -l)"
  drop ;;
clean)
  drop; labs/kafka/run.sh kafka-topics --delete --if-exists --topic "$name.*"; echo "消しました" ;;
esac
