#!/usr/bin/env bash
# 第20章：注文のトピックの件数と金額を、元のファイルと比べ、スキーマの決まりを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/.." && pwd); run=$here/kafka/run.sh
want=$(python3 - "$here/../data/out/medium/order_events/2026-11-29.jsonl" <<'P'
import json, sys
events = {(e := json.loads(line))["event_id"]: e for line in open(sys.argv[1])}
print(f"{sum(e['total_amount'] for e in events.values() if e['type'] == 'placed'):,}")
P
)
got=$("$run" orders.py read "orders-check-$RANDOM")
ok "$(grep -oP '読んだ \K[\d,]+' <<<"$got")" 26,443 "orders-events の件数"
ok "$(grep -oP '合計 \K[\d,]+' <<<"$got")" "$want" "注文の合計（円）"
registry() { kubectl --context kind-shiosai-a get --raw "/api/v1/namespaces/kafka/services/registry:8081/proxy/$1"; }
ok "$(registry config/orders-events-value | grep -oP 'compatibilityLevel":\s*"\K\w+')" FULL "互換性の決まり"
ok "$(registry subjects/orders-events-value/versions | tr -d ' \n')" '[1]' "登録された版"
exit $ng
