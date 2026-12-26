#!/usr/bin/env bash
# 第30章：Paimon と、Fluss のレイク側が、演習データから求めた答えと合うことを確かめる
cd "$(dirname "$0")/../.." || exit 1
out=$(python3 labs/ch30/gw.py states 2026-11-24 2026-11-28 Paimon Flussのレイク側) || exit 1
echo "$out" | tr -s ' ' | awk 'NR == 2 {a = $2 $3 $4} NR > 2 {if ($2 $3 $4 == a) print "OK  " $1 "：答えと同じ"; else {print "NG  " $1 "：答えと違う"; ng = 1}} END {exit ng}'
