#!/usr/bin/env bash
# 第51章：障害を一つ、知らせずに入れる
#   inject.sh <回> [種]      種で決めた順番の、その回の障害を、1 分以内に入れる。15 分たつと、自分で戻す
#   inject.sh release        入れた障害を、いますぐ戻す（止める条件に当てはまったとき）
#   inject.sh open <回>      封を開ける：何を、いつ入れて、いつ戻したか
here=$(realpath "$0"); cd "$(dirname "$here")/../.." || exit 1
D=~/.shiosai-drill; mkdir -p $D
K="kubectl --context kind-shiosai-a"
note() { echo "$(date +%T) $1" >> "$D/$N"; }
pick() { $K -n "$1" get pod -l "$2" -o jsonpath="{.items[0].$3}"; }

network() {     # 集計の作業係（TaskManager）から、Kafka へのパケットを捨てる
  node=$(pick streaming app=gmv-live,component=taskmanager spec.nodeName); ip=$(pick streaming app=gmv-live,component=taskmanager status.podIP)
  rule="FORWARD -s $ip -p tcp --dport 9092 -m comment --comment shiosai-drill -j DROP"
  docker exec "$node" iptables -I $rule
  echo "docker exec $node iptables -D $rule" > $D/undo
  note "通信：gmv-live の TaskManager から Kafka（9092）へのパケットを、すべて捨てた"
}
node() {        # 受付のあるノードを凍らせる。繰り返すときは、前と同じノードにする
  [ -f $D/node ] || pick shop app=shop spec.nodeName > $D/node
  node=$(cat $D/node); docker pause "$node" >/dev/null
  echo "docker unpause $node >/dev/null" > $D/undo
  note "ノード：shop のあるノードを凍らせた（$($K get node "$node" -o jsonpath='{.metadata.labels.topology\.kubernetes\.io/zone}')）"
}
disk() {        # オブジェクトストレージの書き込みを、1 秒に 16KiB にする
  node=$(pick lakehouse app.kubernetes.io/name=rustfs spec.nodeName)
  id=$(pick lakehouse app.kubernetes.io/name=rustfs 'status.containerStatuses[0].containerID'); id=${id#*//}
  group=$(docker exec "$node" find /sys/fs/cgroup/kubelet.slice -type d -name "*$id*" | head -1)
  dev=$(docker exec "$node" stat -c %d /var); dev=$((dev >> 8)):$((dev & 255))
  docker exec "$node" sh -c "echo '$dev wbps=16384' > $group/io.max"
  echo "docker exec $node sh -c \"echo '$dev wbps=max' > $group/io.max\"" > $D/undo
  note "ディスク：オブジェクトストレージ（RustFS）の書き込みを、1 秒に 16KiB にした"
}
release() { [ -f $D/undo ] || return; bash $D/undo; rm -f $D/undo; note "$1"; }

case $1 in
  release) N=$(cat $D/now); release "止める条件で戻した"; echo "戻しました" ;;
  open) cat "$D/$2" ;;
  _run) N=$2; sleep $((RANDOM % 50 + 10)); $3; mine=$(cat $D/undo)
        for _ in $(seq 180); do sleep 5; [ "$(cat $D/undo 2>/dev/null)" = "$mine" ] || exit; done; release "15 分たったので、自分で戻した" ;;
  *) N=$1; echo "$N" > $D/now; : > "$D/$N"
     kind=$(python3 -c "import random; f = ['network', 'node', 'disk']; random.Random(${2:-7}).shuffle(f); print(f[$N - 1])")
     setsid nohup "$here" _run "$N" "$kind" >/dev/null 2>&1 &
     echo "$(date +%T)　$N 回目の訓練を始めます。1 分以内に、何かが起きます" ;;
esac
