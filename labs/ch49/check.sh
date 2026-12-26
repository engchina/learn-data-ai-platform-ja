#!/usr/bin/env bash
# 第49章：一件の注文を送り、トレース、ログ、指標に、同じ番号で残ることを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a"; P=/api/v1/namespaces/monitoring/services
order=$($K -n shop exec deploy/shop -- python buy.py 1 1 | grep -oE '[0-9]+$')
for _ in $(seq 30); do      # 探せるようになるまで、30 秒ほどかかる
  id=$(python3 labs/telemetry/trace.py --find "{span.shiosai.order_id = $order}" 1 5 | cut -c1-32); [ -n "$id" ] && break; sleep 3
done
ok "$(python3 labs/telemetry/trace.py "$id" | grep -oE '(shop|gmv-live|gmv-view)：' | sort -u | tr -d '：' | xargs)" "gmv-live gmv-view shop" "一本のトレースにあるサービス"
ok "$($K get --raw "$P/loki:3100/proxy/loki/api/v1/query_range?query=%7Bservice_name%3D~%22.%2B%22%7D%7Ctrace_id%3D%22$id%22" |
  python3 -c 'import json, sys; print(sum(len(s["values"]) for s in json.load(sys.stdin)["data"]["result"]))')" 2 "同じ番号のログの行数"
series() { python3 labs/monitoring/ask.py 'max(count by (exported_instance) (shiosai_orders_total))' | tail -1; }   # 受付 1 台あたり
$K -n shop exec deploy/shop -- python buy.py 50 50 >/dev/null        # 五つの分類が、どれも一度は出るように
for _ in $(seq 30); do [ "$(series)" = 5 ] && break; sleep 5; done    # 前の Pod の系列が消えるまで、1 分ほどかかる
ok "$(series)" 5 "注文の数の系列"
exit $ng
