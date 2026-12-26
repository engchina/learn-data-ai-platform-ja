#!/usr/bin/env bash
# 第55章：注文から画面までの流れを、何もないクラスターに組み立てる
#   build.sh <組み立てる段階>…      省くと、全部。終わった段階は、もう一度動かしても壊れない
# 依存のない段階は、同時に進める。記録は ~/.shiosai-55/ に残す
cd "$(dirname "$0")/../.." || exit 1
D=~/.shiosai-55; mkdir -p $D
# 各章の道具は、接続の名前 kind-shiosai-a を使う。新しいクラスターを、別のファイルに、同じ名前で入れる
export KUBECONFIG=$D/kubeconfig CLUSTER=shiosai-c
K="kubectl --context kind-shiosai-a"
ns() { $K get namespace "$1" >/dev/null 2>&1 || $K create namespace "$1"; }
ready() { $K -n "$1" rollout status "${@:2}" --timeout=10m; }
load() { kind load docker-image "$@" --name $CLUSTER; }

cluster() {
  kind get clusters | grep -qx $CLUSTER || kind create cluster --config labs/ch55/kind.yaml --image kindest/node:v1.35.8
  rm -f $KUBECONFIG; kind export kubeconfig --name $CLUSTER      # 二度目は、名前がぶつかるので、作り直す
  kubectl config rename-context kind-$CLUSTER kind-shiosai-a
}
images() {      # 自分で作るイメージ（第19・25・49章）
  docker build -q -t shiosai-kafka-client:2.16.2 -f labs/kafka/client.Dockerfile labs/kafka
  docker build -q -t shiosai-flink:2.2.2 labs/flink
  load shiosai-kafka-client:2.16.2 shiosai-flink:2.2.2
}
storage() {     # オブジェクトストレージ（第15章）
  ns lakehouse; labs/lakehouse/secrets.sh
  helm repo add rustfs https://charts.rustfs.com --force-update
  helm --kube-context kind-shiosai-a -n lakehouse upgrade --install rustfs rustfs/rustfs --version 1.1.0 -f labs/lakehouse/rustfs-values.yaml
  ready lakehouse deploy/rustfs
}
kafka() {       # Kafka（第19章）
  ns kafka
  helm --kube-context kind-shiosai-a -n kafka upgrade --install strimzi oci://quay.io/strimzi-helm/strimzi-kafka-operator --version 1.4.0
  ready kafka deploy/strimzi-cluster-operator
  $K -n kafka apply -f labs/kafka/cluster.yaml
  $K -n kafka wait kafka/shiosai-kafka --for=condition=Ready --timeout=15m
}
monitoring() {  # 指標、トレース、ログ（第17・49章）
  ns monitoring
  $K -n monitoring get secret grafana-admin || $K -n monitoring create secret generic grafana-admin --from-literal=password="$(openssl rand -hex 16)"
  $K apply -k labs/monitoring; $K apply -k labs/telemetry/stack
  ready monitoring deploy/prometheus deploy/grafana deploy/tempo deploy/loki deploy/otel-collector
}
flink() {       # Flink のオペレーター（第25章）
  ns streaming
  helm --kube-context kind-shiosai-a -n streaming upgrade --install flink-operator flink-kubernetes-operator \
    --repo https://downloads.apache.org/flink/flink-kubernetes-operator-1.16.1/ --version 1.16.1 -f labs/flink/operator-values.yaml --wait --timeout 10m
}
access() {      # 利用者と権限、秘密の受け渡し（第19・20・25章）
  $K -n kafka apply -f labs/kafka/users.yaml -f labs/kafka/clicks.yaml -f labs/kafka/registry.yaml -f labs/kafka/orders.yaml -f labs/flink/kafka.yaml
  $K -n kafka wait kafkatopic,kafkauser --all --for=condition=Ready --timeout=5m
  $K -n kafka apply -f labs/kafka/client.yaml; ready kafka deploy/registry deploy/kafka-client
  labs/kafka/run.sh schema.py orders-events-value < labs/kafka/schemas/orders-events.avsc
  uv run -q --python 3.12 --with botocore labs/lakehouse/storage.py shiosai-flink flink
  labs/lakehouse/copy-secret.sh rustfs-flink streaming; labs/lakehouse/copy-secret.sh flink streaming kafka
}
app() {         # 受付、集計、画面、約束と知らせ（第49〜51章）
  # && でつなぐと set -e が効かないので、一行ずつ書く
  labs/telemetry/up.sh; labs/telemetry/flink/apply.sh at-least-once
  labs/slo/up.sh; $K apply -f labs/slo/diagnose.yaml
  $K -n shop patch deploy shop --patch-file labs/drill/shop-2.yaml
  python3 labs/slo/rules.py --orders | $K -n monitoring create configmap prometheus-rules --from-file=slo.yml=/dev/stdin --dry-run=client -o yaml | $K apply -f -
  $K -n monitoring rollout restart deploy/prometheus
  ready monitoring deploy/prometheus; ready shop deploy/shop
}
rules() { $K -n monitoring exec deploy/prometheus -- wget -qO- localhost:9090/api/v1/rules; }
check() {       # 知らせの規則が、一度計算されるのを待ってから、検査する
  for i in $(seq 40); do rules | grep -q '"health":"unknown"' || break; sleep 5; done
  for n in 49 50 51; do ./labctl check $n; done
}

run() {         # 一つの段階を動かし、かかった時間を書く
  local t=$SECONDS
  # if の中に書くと set -e が効かず、途中の失敗を見落とす。終了コードは、後で見る
  (set -eo pipefail; "$1") > "$D/$1.log" 2>&1
  if [ $? = 0 ]; then s=OK; else s=NG; touch $D/failed; fi
  printf '%s  %-11s %4d 秒〜%4d 秒（%d 秒）\n' $s "$1" "$t" $SECONDS $((SECONDS - t))
}
rm -f $D/failed
stop() { [ -f $D/failed ] && { echo "止めました。$D/<段階>.log を読んでください"; exit 1; }; }
if [ $# -gt 0 ]; then for s in "$@"; do run "$s"; stop; done; exit; fi
run cluster; stop
for s in images storage kafka monitoring flink; do run $s & done; wait; stop
for s in access app check; do run $s; stop; done
echo "全部で $SECONDS 秒"
