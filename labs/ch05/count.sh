#!/usr/bin/env bash
# 第5章：リーダーのログから、ある範囲の注文の行数と種類を数える
#   labs/ch05/count.sh <最初の番号> <件数>
curl -s http://localhost:15101/log | awk -F'注文 ' -v from="$1" -v n="$2" '
  $2 >= from && $2 < from + n { lines++; if (!seen[$2]++) kinds++ }
  END { printf "行 %d、注文の種類 %d、重複 %d\n", lines, kinds, lines - kinds }'
