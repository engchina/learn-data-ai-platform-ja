#!/usr/bin/env bash
# 第50章：約束の規則と知らせの係が動き、画面の金額が合い、診断の身分が見ることだけできるかを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a"; P=/api/v1/namespaces/monitoring/services
ok "$($K get --raw "$P/prometheus:9090/proxy/api/v1/rules" | python3 -c '
import json, sys
rules = [r for g in json.load(sys.stdin)["data"]["groups"] for r in g["rules"]]
print(sum(r["health"] != "ok" for r in rules) if rules else "規則がない")')" 0 "計算できない規則の数"
ok "$($K get --raw "$P/prometheus:9090/proxy/api/v1/alertmanagers" | python3 -c 'import json, sys; print(len(json.load(sys.stdin)["data"]["activeAlertmanagers"]))')" 1 "つながっている、知らせの係"
ok "$(python3 labs/monitoring/ask.py 'max(shiosai_gmv_drift)' | tail -1)" 0 "画面の金額のずれ（円）"
who="--as system:serviceaccount:shop:diagnose"
ok "$($K auth can-i get pods -n shop $who)" yes "診断の身分が、Pod を見られる"
ok "$($K auth can-i delete pods -n shop $who 2>/dev/null)" no "診断の身分が、Pod を消せる"
exit $ng
