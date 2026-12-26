#!/usr/bin/env bash
# 第25章：SQL のファイルとジョブを、名前空間 streaming に載せる
#   apply.sh                          clicks-per-minute を載せる
#   apply.sh load <並列度> <スロット>   同じ SQL を、負荷用のトピック clicks-load で動かす（あれば、消して作り直す）
cd "$(dirname "$0")" || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
name=clicks-per-minute; change=()
if [ "$1" = load ]; then
  name=clicks-load
  $K delete flinkdeployment/$name --ignore-not-found --timeout=2m >/dev/null
  $K wait pod -l app=$name --for=delete --timeout=2m >/dev/null 2>&1
  change=(-e "s/parallelism: 1/parallelism: $2/" -e "s/numberOfTaskSlots: \"2\"/numberOfTaskSlots: \"$3\"/")
fi
# clicks は clicks-load に、clicks-per-minute は clicks-load-per-minute に読み替える
rename=(); [ "$1" = load ] && rename=(-e "s/'clicks'/'clicks-load'/; s/'clicks-per-minute'/'clicks-load-per-minute'/; s/flink-clicks-per-minute/flink-clicks-load/")
$K create configmap $name-sql --dry-run=client -o yaml --from-literal=$name.sql="$(sed -e '' "${rename[@]}" clicks-per-minute.sql)" | $K apply -f - >/dev/null
sed -e "s/clicks-per-minute/$name/g" "${change[@]}" clicks-per-minute.yaml | $K apply -f -
$K wait flinkdeployment/$name --for=jsonpath='{.status.jobStatus.state}'=RUNNING --timeout=5m
