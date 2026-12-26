#!/usr/bin/env bash
# 第50章：わざと壊す。何が起きるかは、診断の後に読む
cd "$(dirname "$0")/../.." || exit 1
case $1 in
  1) labs/telemetry/flink/apply.sh exactly-once >/dev/null ;;
  2) echo '{"order_id": 999000001, "user_id": 1, "seller_id": 1, "category": "本", "amount": "1,200", "ordered_at": 0}' |
       labs/kafka/run.sh send.py admin orders-live order_id >/dev/null ;;
  3) labs/telemetry/flink/apply.sh at-least-once skip >/dev/null
     # 送る側の一部が、金額にカンマを付けて送り続けている
     python3 -c 'import json, time
for i in range(200): print(json.dumps({"order_id": 999001000 + i, "user_id": 1, "seller_id": 1, "category": "本", "amount": "12,000", "ordered_at": time.time()}, ensure_ascii=False))' |
       labs/kafka/run.sh send.py admin orders-live order_id >/dev/null ;;
esac
echo "$(date +%T)　障害 $1 を入れました"
