#!/usr/bin/env bash
# 第30章：三つのカタログの宣言を、一つの Secret にまとめる。Iceberg は第28章と同じ。値は画面に出さない
set -euo pipefail
K="kubectl --context kind-shiosai-a"
credential=$($K -n lakehouse get secret polaris-flink -o go-template='{{.data.credential | base64decode}}')
key() { $K -n streaming get secret rustfs-flink -o go-template="{{.data.$1 | base64decode}}"; }
iceberg=$($K -n streaming get secret lake-catalog -o go-template='{{index .data "shiosai.yaml" | base64decode}}')
$K -n streaming create secret generic three-catalogs --dry-run=client -o yaml \
  --from-literal=credential="$credential" --from-literal=shiosai.yaml="$iceberg" \
  --from-file=paimon.yaml=/dev/fd/3 --from-file=fluss.yaml=/dev/fd/4 3<<P 4<<F | $K apply -f -
type: paimon
warehouse: s3://shiosai-flink/paimon
s3.endpoint: http://rustfs-svc.lakehouse:9000
s3.path.style.access: "true"
s3.access-key: "$(key access)"
s3.secret-key: "$(key secret)"
P
type: fluss
bootstrap.servers: coordinator-server-hs:9124
F
