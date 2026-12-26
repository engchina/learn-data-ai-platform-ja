#!/usr/bin/env bash
# 第5章：3 台が持っている行数を表示する
for n in 1 2 3; do
  printf 'shiosai-log-%s  ' "$n"
  curl -s --max-time 5 "http://localhost:1510$n/status" || echo "応答なし"
done
