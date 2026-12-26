#!/usr/bin/env bash
# 第26章：いまトピックにある分だけを読む試しのジョブを動かし、終わるまで待つ
#   run.sh windows <待つ秒>   1 日分（clicks-day）を、1 分ごとのウィンドウで数える
#   run.sh carts <待つ秒>     91 日分（clicks-history）から、放棄されたかごを見つける
cd "$(dirname "$0")" || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
case $1 in
  windows) image=shiosai-flink:2.2.2; jar=opt/flink-sql-gateway-2.2.2.jar; in=clicks-day; out=clicks-windows; class=org.apache.flink.table.runtime.application.SqlDriver; args='[--scriptUri, file:///sql/job.sql]' ;;
  carts) image=shiosai-stream:1; jar=usrlib/shiosai-stream.jar; in=clicks-history; out=carts-abandoned; class=shiosai.stream.CartJob; args='[/sql/job.sql]' ;;
esac
$K delete flinkdeployment/clicks-trial --ignore-not-found --timeout=2m >/dev/null
$K wait pod -l app=clicks-trial --for=delete --timeout=2m >/dev/null 2>&1
../kafka/run.sh kafka-topics --delete --if-exists --topic $out >/dev/null; sleep 3
../kafka/run.sh kafka-topics --create --topic $out --partitions 6 --replication-factor 3 >/dev/null
$K create configmap clicks-trial-sql --dry-run=client -o yaml \
  --from-literal=job.sql="$(cat source.sql "$1.sql" | sed "s/@TOPIC@/$in/; s/@DELAY@/$(date -u -d "@$2" +%T)/")" | $K apply -f - >/dev/null
sed "s|@IMAGE@|$image|; s|@JAR@|$jar|; s|\"@CLASS@\"|$class|; s|\"@ARGS@\"|$args|" job.yaml | $K apply -f - >/dev/null
until state=$($K get flinkdeployment/clicks-trial -o jsonpath='{.status.jobStatus.state}') && [[ $state = FINISHED || $state = FAILED ]]; do sleep 2; done
[ "$state" = FINISHED ] && echo "待つ時間 $2 秒：終わりました" || { echo "待つ時間 $2 秒：失敗しました"; exit 1; }
