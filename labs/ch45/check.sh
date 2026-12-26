#!/usr/bin/env bash
# 第45章：Triton が動き、元の PyTorch と同じ答えを返すかを確かめる（GPU がなくても動く）
cd "$(dirname "$0")/../.." || exit 1
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
ok "$(curl -s -o /dev/null -w '%{http_code}' localhost:8045/v2/health/ready)" 200 "配信サーバーの返事"
while read -r model _ _ moved; do ok "$moved" 0 "$model：並び順の変わった商品"; done \
  < <(labs/ch45/py.sh labs/ch45/same.py small-cpu4 large-cpu4 2>/dev/null | tail -n +2)
exit $ng
