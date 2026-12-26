#!/usr/bin/env bash
# 第28章：Polaris の利用者 flink の認証情報から、Flink のカタログの宣言を作り、Secret に置く。値は画面に出さない
set -euo pipefail
K="kubectl --context kind-shiosai-a"
credential=$($K -n lakehouse get secret polaris-flink -o go-template='{{.data.credential | base64decode}}')
$K -n streaming create secret generic lake-catalog --dry-run=client -o yaml --from-file=shiosai.yaml=/dev/stdin <<X | $K apply -f -
type: iceberg
catalog-type: rest
uri: http://polaris.lakehouse:8181/api/catalog
warehouse: shiosai
scope: PRINCIPAL_ROLE:ALL
header.X-Iceberg-Access-Delegation: vended-credentials
credential: "$credential"
X
# Polaris が返すストレージの宛先は rustfs-svc。この名前を、名前空間 streaming からも引けるようにする
$K -n streaming apply -f - <<X
apiVersion: v1
kind: Service
metadata: {name: rustfs-svc}
spec: {type: ExternalName, externalName: rustfs-svc.lakehouse.svc.cluster.local}
X
