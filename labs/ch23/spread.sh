#!/usr/bin/env bash
# 第23章：ブローカーごとの、複製の数・リーダーの数・大きさを表示する
"$(dirname "$0")/../kafka/run.sh" kafka-topics --describe 2>/dev/null |
  awk -F'\t' '/Leader:/ {
    split($4, l, ": "); lead[l[2]]++
    split($5, r, ": "); n = split(r[2], b, ","); for (i = 1; i <= n; i++) rep[b[i]]++ }
    END { for (k in rep) printf "ブローカー %s：複製 %3d、リーダー %3d\n", k, rep[k], lead[k] }' | sort
