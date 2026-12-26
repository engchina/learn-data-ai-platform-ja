#!/usr/bin/env bash
# Ray のクラスターで、プログラムを動かす：labs/ml/ray.sh train.py --name …
# Ray 自身の記録は多いので、プログラムの出力と、失敗と再開の記録だけを見せる。すべて見るなら、先頭に ALL=1 を付ける
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
head=$(k get pod -l ray.io/cluster=shiosai-ray,ray.io/node-type=head --field-selector=status.phase=Running -o name)
[ "$ALL" ] && show=. || show='^[0-9:]{8}  |FailurePolicy|^  (Source|Error count)|^[A-Za-z.]+Error: '
k exec "$head" -c head -- ray job submit --address http://localhost:8265 -- python "/app/$1" "${@:2}" 2>&1 |
  sed -uE 's/^\([A-Za-z]+ pid=[^)]*\) //; s/[0-9]+(\.[0-9]+){3}/<POD_IP>/g; s/(^[A-Za-z.]+Error: .{0,50}).*/\1…/' | grep --line-buffered -E "$show" | awk '!seen[$0]++ { print; fflush() }'
exit "${PIPESTATUS[0]}"
