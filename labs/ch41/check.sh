#!/usr/bin/env bash
# 第41章：列の分類、規則の働き、入口の TLS、監査の記録、前からの利用者を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a "$@"; }
q() { labs/governance/q.sh "$@" | sed -n 3p | tr -d ' '; }
report() { k -n governance exec deploy/audit -- python /app/report.py "$1" | tail -n +2; }
sql="SELECT count(name), count(DISTINCT birth_year % 10), count(DISTINCT prefecture) FROM internal.users"
ok "$(labs/dataspec/ds.sh classes | head -1)" "個人：5 列" "列の分類"
ok "$(q -u analyst "$sql")" "0|1|12" "analyst に見える氏名、年の端数、地域"
ok "$(q -u support "$sql")" "0|1|2" "support（目的なし）"
ok "$(q -u support -p inquiry "$sql")" "16438|10|2" "support（目的 inquiry）"
ok "$(labs/governance/q.sh -u accountant "$sql" | grep -c '断られました')" 1 "accountant への断り"
ok "$(k -n lakehouse exec -i deploy/metrics-api -- python - < labs/ch41/wire.py | grep -c 'Trino .*TLSv1.3$')" 1 "Trino の入口の TLS"
sleep 6
ok "$(report "SELECT string_agg(DISTINCT who) FROM reads WHERE class = '個人' AND shown")" support "個人の列を、そのまま読んだ利用者"
ok "$(labs/lakehouse/sql.sh -u viewer "SELECT count(*) FROM market.orders" | tail -1 | xargs)" 1000000 "前からの利用者 viewer が読めた注文"
ok "$(python3 labs/metrics/get.py /metrics/gmv/values first=2026-09-01 last=2026-11-30 | tail -1 | tr -d ' ')" 7,853,943,003 "指標の API の gmv（円）"
exit $ng
