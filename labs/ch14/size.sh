#!/usr/bin/env bash
# 第14章：表の置き場所の、ファイルの数と大きさ（複製は含めない）
for d in data metadata; do
  docker exec shiosai-client hdfs dfs -count /shiosai/lake/market/orders/$d |
    awk -v d=$d '{printf "%-9s %5d 個  %6.1f MB\n", d, $2, $3 / 1048576}'
done
