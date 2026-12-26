#!/usr/bin/env bash
# 見るための道具。変える操作はない
#   look.sh now                            いま、困っているか（直近 5 分）
#   look.sh alerts                         出ている知らせ。直った後も、しばらく残る
#   look.sh metric '<PromQL>' [分]         指標。分を付けると、その間の変化
#   look.sh slow [分]                      時間のかかった注文のトレースを 3 件
#   look.sh trace <番号>                   一件の注文の道筋
#   look.sh log <サービス> [行]            ログ（shop、gmv-view、gmv-audit）
#   look.sh pods <名前空間>                Pod と、最近のできごと
#   look.sh flink <ジョブ>                 Flink のジョブの状態と、はじめの失敗の原因
#   look.sh sql <ジョブ>                   Flink のジョブの SQL
cd "$(dirname "$0")" || exit 1
export KUBECONFIG=$PWD/kubeconfig
K="kubectl --context kind-shiosai-a"; M=/api/v1/namespaces/monitoring/services
case $1 in
  now) for q in '新しさの許容量を使う速さ（1 以下なら、ふつう）|slo:burn:5m{slo="freshness"}' '正しさの許容量を使う速さ（1 以下なら、ふつう）|slo:burn:5m{slo="correctness"}' \
         '画面に入るまでの秒数（半分の注文）|histogram_quantile(0.5, sum by (le) (rate(shiosai_order_visible_seconds_bucket[5m])))' \
         '1 秒に受け付けた注文|sum(rate(shiosai_orders_total[5m]))' '画面の金額のずれ（円）|max(shiosai_gmv_drift)'; do
         echo "${q%%|*}：$(python3 tools/ask.py "${q#*|}" | tail -1 | awk '{print $NF}')"; done ;;
  alerts) $K get --raw "$M/alertmanager:9093/proxy/api/v2/alerts" | python3 -c 'import json, sys
for a in json.load(sys.stdin): print(a["startsAt"][:19], a["labels"]["alertname"], a["annotations"]["summary"])' ;;
  metric) python3 tools/ask.py ${3:+--since "$3m" --step 60s} "$2" ;;
  slow) python3 tools/trace.py --find '{resource.service.name="shop"}' 3 "${2:-10}" ;;
  trace) python3 tools/trace.py "$2" ;;
  log) $K -n shop logs "deploy/$2" --tail=2000 | grep -v 'HTTP/1.1"' | tail -"${3:-20}" | cut -c1-300 ;;
  pods) $K -n "$2" get pods; $K -n "$2" get events --sort-by=.lastTimestamp | tail -15 | cut -c1-220 ;;
  flink) $K -n streaming get flinkdeployment "$2" -o jsonpath='{.status.lifecycleState} {.status.jobStatus.state}{"\n"}'
         $K -n streaming logs "deploy/$2" --tail=4000 | awk '/^Caused by/ {why = $0} /^[0-9]/ && why {if (!seen[why]++) print substr(why, 1, 400); why = ""}' | tail -5 ;;
  sql) $K -n streaming get configmap "$2-sql" -o go-template='{{range .data}}{{.}}{{end}}' | grep -v "jaas" ;;
  *) sed -n '2,12p' "$0" ;;
esac
