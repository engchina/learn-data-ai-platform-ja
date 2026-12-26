#!/usr/bin/env bash
# 費用を計算して見せる：labs/ch52/cost.sh total | teams | datasets [数] | parts [数] | files <表>
kubectl --context kind-shiosai-a -n cost exec deploy/cost -- python /app/cost.py "$@"
