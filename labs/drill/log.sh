#!/usr/bin/env bash
# 第51章：記録係。時刻を付けて、1 行書く
#   log.sh <回> <役割> <言ったこと、したこと>
echo "$(date +%T) $2：$3" | tee -a ~/.shiosai-drill/"log-$1"
