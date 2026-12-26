#!/usr/bin/env bash
# 列の分類と規則を検査し、合格したら OPA に渡す。分類、規則、利用者を変えたら、これを動かす
set -euo pipefail
cd "$(dirname "$0")/../.."
d=$(mktemp -d); trap 'rm -rf "$d"' EXIT
labs/dataspec/ds.sh classes --json > "$d/columns.json" || { cat "$d/columns.json"; exit 1; }
docker run --rm --name shiosai-opa-test -v "$PWD/labs/governance:/work:ro" openpolicyagent/opa:1.23.3 test /work/policy /work/users.json
k() { kubectl --context kind-shiosai-a -n governance "$@"; }
k create configmap opa-policy --from-file=labs/governance/policy/trino.rego --from-file=labs/governance/users.json \
  --from-file="$d/columns.json" --dry-run=client -o yaml | k apply --server-side --force-conflicts -f - | sed 's/ .*//'
k get deploy opa >/dev/null 2>&1 || exit 0
k rollout restart deploy/opa deploy/audit >/dev/null
k rollout status deploy/opa --timeout=2m | tail -1
k rollout status deploy/audit --timeout=2m | tail -1
