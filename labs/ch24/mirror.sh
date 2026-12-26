#!/usr/bin/env bash
# 第24章：写す係を動かす・止める
#   mirror.sh start         A から B へ（利用者は mirror）
#   mirror.sh start back    B から A へ（A に書くので、利用者は admin）
#   mirror.sh stop
cd "$(dirname "$0")" || exit 1
user=mirror; export MIRROR=mirror.properties
[ "$2" = back ] && { user=admin; export MIRROR=back.properties; }
if [ "$1" = start ]; then
  A_LOGIN=$(kubectl --context kind-shiosai-a -n kafka get secret $user -o jsonpath='{.data.sasl\.jaas\.config}' | base64 -d)
  export A_LOGIN
  docker compose --profile mirror up -d mirror 2>&1 | grep -E 'mirror (Started|Running)'
else
  docker compose --profile mirror rm -sf mirror 2>&1 | grep -E 'mirror Removed'
fi
