#!/usr/bin/env bash
# 第28章：イベントのファイルの一部を、小分けにして、少しずつ orders-events に送る
#   slices.sh <ファイル> <何行目から> <1 回の行数> <回数>
cd "$(dirname "$0")/../.." || exit 1
total=0 ng=0
for ((i = 0; i < $4; i++)); do
  first=$(($2 + i * $3)); last=$((first + $3 - 1))
  sed -n "${first},${last}p" "$1" | labs/kafka/run.sh orders.py send >/dev/null 2>&1 && total=$((total + $3)) || ng=$((ng + 1))
done
echo "送り終えました：$4 回、$total 件$([ $ng -gt 0 ] && echo "。届いたと確かめられなかったのは $ng 回")"
