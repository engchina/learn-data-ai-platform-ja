#!/usr/bin/env bash
# 費用を計算するサービスを、名前空間 cost に建てる。二度目からは、設定とプログラムを載せ直す
set -e; cd "$(dirname "$0")/../.."
k() { kubectl --context kind-shiosai-a "$@"; }
k create namespace cost --dry-run=client -o yaml | k apply -f - | cut -d/ -f1,2
k -n cost get secret rustfs-cost >/dev/null 2>&1 || uv run -q --python 3.12 --with botocore python labs/ch52/lister.py
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
# 持ち主は、データセットの仕様（第37章）の owner から写す
python3 - > "$work/owners.json" <<'P'
import json, pathlib, re
owners = json.loads(pathlib.Path("labs/ch52/owners.json").read_text())
specs = [p.read_text() for p in sorted(pathlib.Path("labs/dataspec/specs").glob("*.yaml"))]
owners["datasets"] = {re.search(r"^name: *(\S+)", s, re.M)[1]: re.search(r"^owner: *(\S+)", s, re.M)[1] for s in specs}
print(json.dumps(owners, ensure_ascii=False))
P
jobs=~/shiosai-cost/jobs.json; [ -f "$jobs" ] || jobs=/dev/null
[ "$jobs" = /dev/null ] && echo '{}' > "$work/jobs.json" || cp "$jobs" "$work/jobs.json"
k -n cost create configmap cost-app --from-file=labs/ch52/app --from-file=labs/ch52/rates.json \
  --from-file="$work/owners.json" --from-file="$work/jobs.json" --dry-run=client -o yaml | k apply -f - >/dev/null
k apply -f labs/ch52/cost.yaml >/dev/null
k -n cost rollout restart deploy/cost >/dev/null; k -n cost rollout status deploy/cost --timeout=3m | tail -1
