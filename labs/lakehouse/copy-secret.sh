#!/usr/bin/env bash
# Secret を、ほかの名前空間へ写す。値は画面に出さない
#   copy-secret.sh <Secret の名前> <写す先の名前空間> [元の名前空間。なければ lakehouse]
K="kubectl --context kind-shiosai-a"
$K -n "${3:-lakehouse}" get secret "$1" -o json |
  python3 -c '
import json, sys
s = json.load(sys.stdin)
s["metadata"] = {"name": s["metadata"]["name"]}
print(json.dumps(s))' | $K -n "$2" apply -f -
