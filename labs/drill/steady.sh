#!/usr/bin/env bash
# 第51章：ふだんの姿かどうかを確かめる。訓練の前と、直した後に使う
#   steady.sh [分]     その分数だけ待ってもよい（既定は、待たない）
cd "$(dirname "$0")/../.." || exit 1
ask() { python3 labs/monitoring/ask.py "$1" 2>/dev/null | tail -1 | awk '{print $NF}' | tr -d ','; }
ng=0; ok() { if python3 -c "import sys; sys.exit(not ($2))" 2>/dev/null; then echo "OK  $1"; else echo "NG  $1"; ng=1; fi; }
for _ in $(seq $((${1:-0} * 6 + 1))); do
  ng=0
  orders=$(ask 'sum(rate(shiosai_orders_total[1m]))'); late=$(ask 'slo:burn:5m{slo="freshness"}'); gap=$(ask 'max(shiosai_gmv_drift)')
  out=$(ok "1 秒の注文：${orders}" "float('$orders') > 1.5"; ok "許容量を使う速さ（5 分）：${late}" "float('$late') < 1"; ok "照合の差：${gap} 円" "float('$gap') == 0")
  grep -q "^NG" <<< "$out" && ng=1
  [ $ng = 0 ] && break; [ "${1:-0}" = 0 ] || sleep 10
done
echo "$out"; exit $ng
