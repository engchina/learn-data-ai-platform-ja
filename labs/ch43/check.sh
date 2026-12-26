#!/usr/bin/env bash
# 第43章：Ray のワーカー、学習データの版、ワーカーの数を変えた結果、再開した結果を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a -n ml "$@"; }
ok "$(k get raycluster shiosai-ray -o jsonpath='{.status.availableWorkerReplicas}')" 4 "動いているワーカー"
port=$(k get pod -l ray.io/node-type=head --field-selector=status.phase=Running -o name)
ok "$(k exec "$port" -c head -- python -c "
import urllib.request as u, urllib.error
try: print(u.urlopen('http://localhost:8265/api/cluster_status').status)
except urllib.error.HTTPError as e: print(e.code)" 2>/dev/null)" 401 "トークンのない人への答え"
table=$(labs/ml/runs.sh workers-1 workers-2 workers-4 linear small large stopped)
col() { awk -v n="$1" -v c="$2" '$1 == n { print $c }' <<<"$table"; }
ok "$(for n in 1 2 4; do col "workers-$n" 9; done | sort -u | wc -l)" 1 "ワーカーの数を変えたときの、AUC の種類"
ok "$(col stopped 8) $(col stopped 9)" "$(col large 8) $(col large 9)" "止めて再開したモデルの、損失と AUC"
exit $ng
