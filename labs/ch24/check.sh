#!/usr/bin/env bash
# 第24章の確かめ（./labctl check 24）
cd "$(dirname "$0")/../.." || exit 1
ok() { if [ "$2" = "$3" ]; then echo "OK  $1：$2"; else echo "NG  $1：$2（期待は $3）"; bad=1; fi; }
K="kubectl --context kind-shiosai-a -n kafka"
ok "拠点 A の入口" "$($K get kafka shiosai-kafka -o jsonpath='{.status.listeners[*].name}')" "plain site"
ok "拠点 A の状態" "$($K get kafka shiosai-kafka -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}')" True
ok "拠点 B のブローカー" "$(docker ps --filter 'name=^shiosai-b-[123]$' --format x | wc -l)" 3
ok "拠点 B に写した clicks、orders-events、_schemas" "$(labs/kafka/run.sh labs/ch24/app.py same clicks orders-events _schemas | grep -c 中身も順番も同じ)" 3
exit "${bad:-0}"
