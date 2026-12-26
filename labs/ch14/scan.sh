#!/usr/bin/env bash
# 第14章：出品者 1 人、1 日分、全体の三つの照会で、読む量を比べる
sum="SELECT count(*), sum(total_amount), count(status) FROM lake.market.orders"
"$(dirname "$0")/../ch13/submit.sh" labs/ch14/scan.py \
  "出品者 1 人" "$sum WHERE seller_id = 2446" \
  "1 日分     " "$sum WHERE ordered_at >= '2026-10-14' AND ordered_at < '2026-10-15'" \
  "全体       " "$sum"
