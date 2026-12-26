#!/usr/bin/env bash
# 第55章：トピックの注文と、画面が数えた注文を並べる
cd "$(dirname "$0")/../.." || exit 1
labs/kafka/run.sh labs/ch55/twice.py 0
kubectl --context kind-shiosai-a -n shop exec deploy/gmv-view -- python -c 'import json, urllib.request as u
d = json.load(u.urlopen("http://localhost:8000/gmv")); print("画面の注文 {orders:,} 件、流通総額 {gmv:,} 円".format(**d))'
python3 labs/monitoring/ask.py 'max(shiosai_gmv_drift)' | tail -1 | sed 's/^/照合の差（円）：/'
