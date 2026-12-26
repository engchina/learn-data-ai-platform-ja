#!/usr/bin/env bash
# 第34章：効いた設定、止めたときの続き方、画面を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/../.." && pwd); cd "$here/.lab/ch34" 2>/dev/null || { echo "NG  測定の結果がありません"; exit 1; }
get() { python3 -c "import json, sys; d = json.load(open(sys.argv[1])); print($2)" "$1" 2>/dev/null; }
ok "$(python3 -c "
import json
last = lambda n: json.load(open(n + '.json'))['last']
print(min(('create40', 'batch4', 'parallel6'), key=last))" 2>/dev/null)" parallel6 "最後の一つがいちばん早い設定"
ok "$(get stop-one.json "d['success'], d['runs'], d['two_pods']")" "120 120 0" "1 台で止めたときの成功、実行、二つの Pod"
ok "$(get stop-two.json "d['success'], d['runs'], d['two_pods']")" "120 120 0" "2 台で止めたときの成功、実行、二つの Pod"
map=$(kubectl --context kind-shiosai-a -n monitoring get deploy grafana -o jsonpath='{.spec.template.spec.volumes[*].configMap.name}' | tr ' ' '\n' | grep dashboards)
ok "$(kubectl --context kind-shiosai-a -n monitoring get cm "$map" -o json | grep -c '"airflow.json"')" 1 "Grafana の画面"
exit $ng
