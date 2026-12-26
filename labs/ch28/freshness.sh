#!/usr/bin/env bash
# 第28章：チェックポイントの間隔を変えて、鮮度とファイルの数を比べる
#   freshness.sh <秒>…
cd "$(dirname "$0")/../.." || exit 1
f=data/out/medium/order_events/2026-11-30.jsonl
line=12001
for every in "$@"; do
  table=orders_trial_$every
  labs/lakehouse/sql.sh "DROP TABLE IF EXISTS market.$table; $(sed "s/orders_stream/$table/" labs/ch28/table.sql)" || exit 1
  labs/ch28/apply.sh trial "$every" "$table" >/dev/null
  sleep 10
  labs/ch28/slices.sh $f $line 50 45 >/dev/null; line=$((line + 2250))
  sleep $((every + 10))
  echo "$every 秒ごと"
  labs/lakehouse/sql.sh "$(sed "s/@TABLE@/$table/g" labs/ch28/freshness.sql)"
done
