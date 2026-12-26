#!/usr/bin/env bash
# 止めていた shiosai-a を起動する。inotify の上限が 128 の端末では、全部の Pod が一度に起きると、通信の部品
# kube-proxy が上限に当たって起動できない。ほかの Pod を一度止め、kube-proxy を先に起動してから、もとの数に戻す
#   revive.sh          動かしていないときは、起動する。動いているときは、調子の悪い kube-proxy だけを直す
# 第55章の shiosai-c は、labs/ch55/env.sh を読み込んでから動かす（CLUSTER と KUBECONFIG が入る）
CLUSTER=${CLUSTER:-shiosai-a}; K="kubectl --context kind-shiosai-a"; keep=~/.shiosai-revive-$CLUSTER
docker start $(kind get nodes --name $CLUSTER) >/dev/null
until $K get nodes >/dev/null 2>&1; do sleep 3; done
$K wait nodes --all --for=condition=Ready --timeout=5m >/dev/null
bad() { $K -n kube-system get pods -l k8s-app=kube-proxy --no-headers | awk '$2 != "1/1" {print $1}'; }
sleep 40
if [ -z "$(bad)" ]; then echo "kube-proxy は、全部動いています"; exit; fi
echo "起動できない kube-proxy：$(bad | wc -l) 個。ほかの Pod を、一度止めます"
[ -s $keep ] || $K get deploy -A -l type!=flink-native-kubernetes --no-headers -o custom-columns=:.metadata.namespace,:.metadata.name,:.spec.replicas |
  awk '$1 != "kube-system" && $3 > 0' > $keep      # Flink のジョブは、オペレーターに任せる
while read -r ns name _; do $K -n "$ns" scale deploy "$name" --replicas=0 >/dev/null; done < $keep
sleep 30
for _ in $(seq 10); do
  [ -z "$(bad)" ] && break
  $K -n kube-system delete pod $(bad) --grace-period=1 >/dev/null; sleep 20
done
while read -r ns name n; do $K -n "$ns" scale deploy "$name" --replicas="$n" >/dev/null; done < $keep
[ -z "$(bad)" ] && rm $keep && echo "kube-proxy を起動し、ほかの Pod を、もとの数に戻しました" && exit
echo "まだ起動できません。使わない部品を止めてから、もう一度動かしてください"; exit 1
