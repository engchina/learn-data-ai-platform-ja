#!/usr/bin/env bash
# 第30章：Fluss からレイクへ移すジョブを始める。Polaris の認証情報は、Pod の環境変数から渡す
cd "$(dirname "$0")" || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
$K apply -f tiering.yaml
$K wait flinkdeployment/tiering --for=jsonpath='{.status.jobManagerDeploymentStatus}'=READY --timeout=3m
$K exec deploy/tiering -- sh -c '
  P=http://polaris.lakehouse:8181/api/catalog
  bin/flink run -d -t remote -Drest.address=tiering-rest opt/fluss-flink-tiering-1.0.0.jar \
    --fluss.bootstrap.servers coordinator-server-hs:9124 \
    --datalake.format iceberg --datalake.iceberg.type rest \
    --datalake.iceberg.io-impl org.apache.iceberg.aws.s3.S3FileIO \
    --datalake.iceberg.uri $P --datalake.iceberg.oauth2-server-uri $P/v1/oauth/tokens \
    --datalake.iceberg.warehouse shiosai --datalake.iceberg.scope PRINCIPAL_ROLE:ALL \
    --datalake.iceberg.credential "$POLARIS_CREDENTIAL" \
    --datalake.iceberg.header.X-Iceberg-Access-Delegation vended-credentials' 2>&1 | grep -E "submitted|Exception|rror" | cut -c1-300
