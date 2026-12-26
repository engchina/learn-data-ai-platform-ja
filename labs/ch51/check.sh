#!/usr/bin/env bash
# 第51章：障害が残っていないこと、受付が 2 台に分かれていること、「注文が来ない」の規則が動いていることを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a"
ok "$(for n in $(kind get nodes --name "${CLUSTER:-shiosai-a}"); do docker exec "$n" iptables -S FORWARD 2>&1; done | grep -c shiosai-drill)" 0 "残っている、通信の障害"
ok "$(docker ps -q --filter status=paused --filter name="${CLUSTER:-shiosai-a}" | wc -l)" 0 "凍ったままのノード"
ok "$($K -n shop get pod -l app=shop --field-selector status.phase=Running -o jsonpath='{range .items[*]}{.spec.nodeName}{"\n"}{end}' | sort -u | wc -l)" 2 "受付のあるノードの数"
ok "$($K get --raw /api/v1/namespaces/monitoring/services/prometheus:9090/proxy/api/v1/rules | python3 -c '
import json, sys
print(next((r["state"] for g in json.load(sys.stdin)["data"]["groups"] for r in g["rules"] if r["name"] == "注文が来ない"), "ない"))')" inactive "規則「注文が来ない」の様子"
ok "$(python3 labs/monitoring/ask.py 'max(shiosai_gmv_drift)' | tail -1)" 0 "画面の金額のずれ（円）"
exit $ng
