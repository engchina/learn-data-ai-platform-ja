#!/usr/bin/env bash
# 第22章：送る側の設定を変えて測る
#   measure.sh max     出せるだけの速さで、設定を一つずつ変える
#   measure.sh rates   速さを決めて、はじめの設定と、決めた設定を比べる
cd "$(dirname "$0")" || exit 1
p() { python3 perf.py "$@"; }
echo "設定             指定    MB/秒  中央値     p99  大きさ   （遅れはミリ秒）"
batch="batch.size=131072 linger.ms=20"
if [ "$1" = max ]; then
  p はじめ max acks=all
  p acks=1 max acks=1
  p まとめる max acks=all $batch
  p lz4 max acks=all compression.type=lz4
  p zstd max acks=all compression.type=zstd
  p まとめて-lz4 max acks=all $batch compression.type=lz4
  p まとめて-zstd max acks=all $batch compression.type=zstd
else
  for r in 5 10 20 30 40; do p はじめ $r acks=all; done
  for r in 5 10 20 40 60 80 100; do p まとめて-zstd $r acks=all $batch compression.type=zstd; done
fi
