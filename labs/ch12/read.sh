#!/usr/bin/env bash
# 第12章：複製と EC の場所の、同じファイルを読み、かかった時間と中身の指紋（md5）を比べる
for d in rep ec; do
  docker exec shiosai-client bash -c '
    began=$(date +%s%N)
    sum=$(timeout 60 hdfs dfs -cat "/shiosai/ec-test/'$d'/2026-1*.jsonl" 2>/tmp/error | md5sum | cut -c1-8)
    printf "%-4s %4.1f 秒  %s  %s\n" '$d' "$(( ($(date +%s%N) - began) / 100000000 ))e-1" "$sum" \
      "$(grep -oE "(Could not obtain block|[0-9]+ missing blocks)" /tmp/error | head -1)"'
done
