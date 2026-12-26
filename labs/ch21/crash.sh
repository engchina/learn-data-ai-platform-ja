#!/usr/bin/env bash
# 第21章：Kafka の Java を、後始末なしで落とす   crash.sh <Pod>
kubectl --context kind-shiosai-a -n kafka exec "$1" -c kafka -- bash -c '
  for p in /proc/[0-9]*; do
    [ "$(cat $p/comm 2>/dev/null)" = java ] && kill -KILL ${p#/proc/}
  done' 2>/dev/null
echo "$1 を落としました"
