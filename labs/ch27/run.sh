#!/usr/bin/env bash
# 第27章：人ごとの閲覧の記録を覚えるジョブ view-history を、設定を変えて動かす（前のものは、消して作り直す）
#   run.sh <1 件ごとに休むミリ秒> [Flink の設定 名前=値]…
cd "$(dirname "$0")" || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
sleep_ms=$1; shift
$K delete flinkdeployment/view-history --ignore-not-found --timeout=2m >/dev/null
$K wait pod -l app=view-history --for=delete --timeout=2m >/dev/null 2>&1
# 第26章の表の宣言を使う。終わりを決めず、読み続ける
$K create configmap view-history-sql --dry-run=client -o yaml \
  --from-literal=job.sql="$(sed "s/@TOPIC@/clicks-history/; s/@DELAY@/00:45:00/; /scan.bounded.mode/d; /watermark.emit/d; s/flink-ch26/flink-view-history/" ../ch26/source.sql)" |
  $K apply -f - >/dev/null
extra=$(for c in "$@"; do echo "    ${c%%=*}: \"${c#*=}\""; done)
awk -v extra="$extra" '/# @SETTINGS@/ {if (extra != "") print extra; next} {print}' job.yaml |
  sed "s/@SLEEP@/$sleep_ms/" | $K apply -f - >/dev/null
$K wait flinkdeployment/view-history --for=jsonpath='{.status.jobStatus.state}'=RUNNING --timeout=5m >/dev/null && echo "動き始めました：休み $sleep_ms ミリ秒 $*"
