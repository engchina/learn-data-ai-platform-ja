#!/usr/bin/env bash
# 一日分の注文の CSV を、検査に合格したときだけ market.orders に公開する
#   labs/ch40/load.sh data/out/medium/orders/2026-10-14.csv
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
cp "$1" "$d/day.csv"
cp labs/ch40/load_day.py labs/airflow/jobs/{audit,lake}.py labs/airflow/jobs/spark.conf "$d"
labs/dataspec/ds.sh source orders > "$d/source.json"
k get secret polaris-spark -o go-template='{{.data.credential | base64decode}}' > "$d/credential"
# 認証情報もファイルも、標準入力で渡す
tar -C "$d" -c . | k exec -i deploy/spark-client -- bash -c '
  umask 077; d=$(mktemp -d); trap "rm -rf $d" EXIT; cd "$d"; tar -x --no-same-owner
  export POLARIS_CREDENTIAL=$(cat credential)
  /opt/spark/bin/spark-submit --properties-file spark.conf --master "local[3]" \
    --conf spark.ui.enabled=false load_day.py 2>err || { s=$?; grep -E "Error|Exception" err | head -3; exit $s; }' 2>/dev/null
