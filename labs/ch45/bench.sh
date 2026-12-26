#!/usr/bin/env bash
# 第45章：公式の測定の道具 perf_analyzer で、速さを測る
#   bench.sh <1 回に送る商品の数> <同時に送る数>… -- <モデル>…
rows=$1; shift; n=(); while [ "$1" != -- ]; do n+=("$1"); shift; done; shift
echo 'モデル               商品  同時    回／秒      半分が      99% が'
for model in "$@"; do for c in "${n[@]}"; do
  out=$(mktemp)
  uvx -q --python 3.12 --from perf-analyzer==2.61.0 perf_analyzer -m "$model" -u localhost:8045 -b "$rows" \
    --concurrency-range "$c" --measurement-interval 4000 --stability-percentage 30 --percentile 99 -f "$out" >"$out.log" 2>&1 || {
    grep -q stable "$out.log" && echo "$model（同時 $c）：10 回測っても、値が 30% 以内に落ち着かない" || tail -3 "$out.log"; continue; }
  python3 - "$model" "$rows" "$c" "$out" <<'P'
import csv, sys
model, rows, c, path = sys.argv[1:]
r = list(csv.DictReader(open(path)))[-1]
rate = float(r["Inferences/Second"])
print(f"{model:<21}{rows:>4}{c:>6}{rate / int(rows):>10,.0f}{float(r['p50 latency']) / 1000:>9.2f} ms{float(r['p99 latency']) / 1000:>8.2f} ms")
P
  rm -f "$out" "$out.log"
done; done
