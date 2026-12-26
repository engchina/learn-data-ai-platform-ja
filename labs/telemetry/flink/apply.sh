#!/usr/bin/env bash
# 第49章：ジョブ gmv-live を載せる
#   apply.sh [exactly-once|at-least-once] [読めない注文の扱い]
#     stop：止まる（既定）　skip：読み飛ばす　text：金額を文字で受け、「1,200」も読む（第50章）
cd "$(dirname "$0")" || exit 1
K="kubectl --context kind-shiosai-a -n streaming"
kafka=$(cat <<'S'
'properties.bootstrap.servers' = 'shiosai-kafka-kafka-bootstrap.kafka:9092',
  'properties.security.protocol' = 'SASL_PLAINTEXT',
  'properties.sasl.mechanism' = 'SCRAM-SHA-512',
  'properties.sasl.jaas.config' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.security.scram.ScramLoginModule required username="flink" password="${directory:/users/flink:password}";',
  'properties.config.providers' = 'directory',
  'properties.config.providers.directory.class' = 'org.apache.flink.kafka.shaded.org.apache.kafka.common.config.provider.DirectoryConfigProvider'
S
)
sql=$(python3 -c 'import sys; print(open("gmv-live.sql").read().replace("@KAFKA@", sys.argv[1]).replace("@GUARANTEE@", sys.argv[2]))' "$kafka" "${1:-exactly-once}")
case ${2:-stop} in
  skip) # 読めない項目は、NULL になるだけ。注文ごと飛ばすには、NULL の注文を除く
        sql=$(sed "0,/orders_live (/s//orders_raw (/; 0,/'format' = 'json'/s//'format' = 'json', 'json.ignore-parse-errors' = 'true'/" <<< "$sql")
        sql+=$'\nCREATE TEMPORARY VIEW orders_live AS\nSELECT * FROM orders_raw WHERE amount IS NOT NULL;\n' ;;
  text) sql=$(sed '0,/orders_live (/s//orders_text (/; 0,/amount BIGINT/s//amount STRING/' <<< "$sql")
        sql+=$'\nCREATE TEMPORARY VIEW orders_live AS\nSELECT order_id, CAST(REPLACE(amount, \',\', \'\') AS BIGINT) AS amount, ordered_at, headers FROM orders_text;\n' ;;
esac
$K create configmap gmv-live-sql --dry-run=client -o yaml --from-literal=gmv-live.sql="$sql" | $K apply -f - >/dev/null
# SQL が変わったら、ジョブを入れ替える。印を、Pod の注釈に入れる
sed "s/@SUM@/$(echo "$sql" | sha256sum | cut -c1-12)/" gmv-live.yaml | $K apply -f -
state() { $K get flinkdeployment gmv-live -o jsonpath='{.metadata.generation} {.status.observedGeneration} {.status.lifecycleState} {.status.jobStatus.state}'; }
for _ in $(seq 100); do
  read -r want seen life job <<< "$(state)"
  [ "$want $life $job" = "$seen STABLE RUNNING" ] && echo "gmv-live：動いています（${1:-exactly-once}${2:+、$2}）" && exit 0
  sleep 3
done
echo "gmv-live が動きません：$(state)"; exit 1
