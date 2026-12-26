#!/usr/bin/env bash
# 第43章：学習の途中で、ワーカーの Pod を一つ、いきなり止める。大きいモデルと同じ条件で動かす
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
labs/ml/ray.sh train.py --name stopped --epochs 6 |
  grep --line-buffered -v 'Error: ' | while IFS= read -r line; do
  echo "$line"
  if [[ $line == *" 3 回目 "* && ! $done ]]; then
    done=1; pod=$(k get pod -l ray.io/node-type=worker -o name | tail -1)
    k delete "$pod" --grace-period=0 --force >/dev/null 2>&1
    echo "$(date +%T)  ---- ワーカーの Pod を一つ止めました ----"
  fi
done
