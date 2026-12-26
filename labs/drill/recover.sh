#!/usr/bin/env bash
# 第51章：止まりきった（FAILED）Flink のジョブを、最後のチェックポイントから建て直す
#   recover.sh <ジョブ>
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
[ "$($K get flinkdeployment "$1" -o jsonpath='{.status.jobStatus.state}')" = FAILED ] || { echo "$1 は、止まりきっていません。何もしません"; exit; }
id=$($K get flinkdeployment "$1" -o jsonpath='{.status.jobStatus.jobId}')
last=$(python3 labs/monitoring/ask.py "max(last_over_time(flink_jobmanager_job_lastCompletedCheckpointId{job_id=\"$id\"}[6h]))" | tail -1 | tr -d ', ')
[[ $last =~ ^[0-9]+$ ]] || { echo "最後のチェックポイントが分かりません"; exit 1; }
path=s3://shiosai-flink/checkpoints/$id/chk-$last
nonce=$($K get flinkdeployment "$1" -o jsonpath='{.spec.job.savepointRedeployNonce}')
echo "最後のチェックポイント：$last 番"
$K patch flinkdeployment "$1" --type merge -p "{\"spec\": {\"job\": {\"initialSavepointPath\": \"$path\", \"savepointRedeployNonce\": $((${nonce:-0} + 1))}}}"
sleep 10; $K wait flinkdeployment/"$1" --for=jsonpath='{.status.jobStatus.state}'=RUNNING --timeout=5m
