#!/usr/bin/env bash
# 第47章：実験の判断、入力の変化の日、切替えの結果を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
ok "$(k get deploy ranker -o jsonpath='{.status.readyReplicas}')" 2 "動いている ranker の Pod"
ok "$(labs/ch47/py.sh experiment.py judge ab 1 2 | grep -c ^OK)" 2 "実験で守れた基準"
day=$(python3 -c "import json; print(json.load(open('data/out/medium/answers.json'))['drift']['date'])")
ok "$(labs/ch47/py.sh drift.py | sed -n 's/.*超えた日：//p')" "$day" "入力の変化を見つけた日"
now=$(labs/ch47/py.sh ranker_client.py)
ok "$(python3 -c "import json, sys; c = json.loads(sys.argv[1]); print(c['champion'], c['percent'])" "$now")" "2 0" "いま使う版と、比べている割合"
ok "$(labs/ch44/registry.sh | awk 'NR > 1 { print $1 $2 }' | xargs)" "1previous 2champion" "登録した版の別名"
exit $ng
