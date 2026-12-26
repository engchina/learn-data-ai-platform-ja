#!/usr/bin/env bash
# 第26章：待つ時間を変えて、放棄されたかごを数え、answers.json と比べる
#   carts.sh <待つ秒>…
cd "$(dirname "$0")/../.." || exit 1
for wait in "$@"; do
  labs/ch26/run.sh carts "$wait" || exit 1
  python3 labs/ch26/answers.py
done
