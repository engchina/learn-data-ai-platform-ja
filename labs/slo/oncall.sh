#!/usr/bin/env bash
# 第50章：~/shiosai-oncall に、診断する AI の作業場所を作る。鍵は 8 時間で切れる
set -e
cd "$(dirname "$0")"
K="kubectl --context kind-shiosai-a"; D=~/shiosai-oncall
$K apply -f diagnose.yaml
mkdir -p $D/tools; cp oncall/look.sh oncall/runbook.md $D/; cp ../monitoring/ask.py ../telemetry/trace.py $D/tools/
server=$(kubectl config view -o jsonpath='{.clusters[?(@.name=="kind-shiosai-a")].cluster.server}')
kubectl config view --raw -o jsonpath='{.clusters[?(@.name=="kind-shiosai-a")].cluster.certificate-authority-data}' | base64 -d > $D/ca.crt
export KUBECONFIG=$D/kubeconfig; rm -f "$KUBECONFIG"
kubectl config set-cluster kind-shiosai-a --server="$server" --certificate-authority=$D/ca.crt --embed-certs=true >/dev/null
kubectl config set-credentials diagnose --token="$(KUBECONFIG=~/.kube/config $K -n shop create token diagnose --duration=8h)" >/dev/null
kubectl config set-context kind-shiosai-a --cluster=kind-shiosai-a --user=diagnose >/dev/null
chmod 600 "$KUBECONFIG"; rm $D/ca.crt
for q in "get secrets -n shop" "delete pods -n shop" "patch flinkdeployments.flink.apache.org -n streaming" "get pods -n shop" "get flinkdeployments.flink.apache.org -n streaming"; do
  printf '%-58s %s\n' "$q" "$(kubectl --context kind-shiosai-a auth can-i $q 2>/dev/null)"
done
