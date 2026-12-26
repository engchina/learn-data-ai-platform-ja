#!/usr/bin/env bash
# 第10章：1 年分に見立てたクリックが、JSON と Parquet の両方に同じ数だけあるかを確かめる
set -uo pipefail
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
got=$(docker exec -e HADOOP_USER_NAME=batch shiosai-spark spark-sql --master 'local[4]' -e '
SELECT count(*), count(DISTINCT event_id) FROM parquet.`/shiosai/marts/clicks_year`;
SELECT count(*) FROM text.`/shiosai/marts/clicks_year_json`;' 2>/dev/null)
ok "$(sed -n 1p <<<"$got" | cut -f1)" 20099936 "Parquet の行数（二重に届いた分を含む）"
ok "$(sed -n 1p <<<"$got" | cut -f2)" 19999492 "別々のイベントの数"
ok "$(sed -n 2p <<<"$got")" 20099936 "JSON の行数"
exit $ng
