#!/usr/bin/env bash
# 索引が 20,000 件を超えたところで、索引の Pod を一つ、強制的に消す
count() { "$(dirname "$0")/db.sh" -At -c 'SELECT count(*) FROM listings'; }
until [ "$(count)" -gt 20000 ]; do sleep 1; done
pod=$(kubectl --context kind-shiosai-a -n rag get pod -l app=indexer -o name | head -1)
kubectl --context kind-shiosai-a -n rag delete "$pod" --grace-period=0 --force >/dev/null 2>&1
echo "$(count) 件まで書いたところで、索引の Pod を一つ止めました"
