#!/usr/bin/env bash
# kafka-client の中で、Kafka に付いてくるコマンドか、Python のプログラムを動かす
#   labs/kafka/run.sh [-u 利用者] kafka-topics --list      コマンド（利用者を省くと admin）
#   labs/kafka/run.sh send.py <引数…> < 送るファイル         labs/kafka の Python
#   labs/kafka/run.sh labs/ch20/x.py <引数…>               ほかの場所の Python
user=admin; [ "$1" = -u ] && { user=$2; shift 2; }
program=$1; shift
here=$(cd "$(dirname "$0")" && pwd)
pod() { kubectl --context kind-shiosai-a -n kafka exec -i deploy/kafka-client -c "$@"; }
if [[ $program == *.py ]]; then
  [ -f "$program" ] && dir=$(dirname "$program") || dir=$here
  to=/tmp/$(basename "$(cd "$dir" && pwd)")      # 章ごとに分けて置く
  { tar c -C "$here" $(cd "$here" && ls ./*.py) && tar c -C "$dir" "$(basename "$program")"; } |
    pod py -- sh -c 'mkdir -p "$0" && tar x -i -C "$0"' "$to" || exit 1
  pod py -- python "$to/$(basename "$program")" "$@"
else
  pod cli -- bash -c '
    umask 077; conf=$(mktemp); trap "rm -f $conf" EXIT
    { echo security.protocol=SASL_PLAINTEXT; echo sasl.mechanism=SCRAM-SHA-512
      echo "sasl.jaas.config=$(cat "/users/$0/sasl.jaas.config")"; } > "$conf"
    program=$1; shift
    "/opt/kafka/bin/$program.sh" --bootstrap-server shiosai-kafka-kafka-bootstrap:9092 --command-config "$conf" "$@" 2> >(grep -v " WARN " >&2)
  ' "$user" "$program" "$@"
fi
