#!/usr/bin/env bash
# 第9章：日次売上の合計を正解と比べ、Parquet に全件があるかを確かめる
set -uo pipefail
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
got=$(docker exec -e HADOOP_USER_NAME=batch shiosai-spark spark-sql --master 'local[4]' -e '
SELECT sum(item_sales) FROM parquet.`/shiosai/marts/category_daily_sales`;
SELECT count(*) FROM parquet.`/shiosai/parquet/clicks`;
SELECT count(*) FROM parquet.`/shiosai/parquet/listings`;' 2>/dev/null)
ok "$(sed -n 1p <<<"$got")" 6640240730 "取消しを除く商品の金額の合計"
ok "$(sed -n 2p <<<"$got")" 5024984 "クリックの行数"
ok "$(sed -n 3p <<<"$got")" 60000 "出品の行数"
exit $ng
