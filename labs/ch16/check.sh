#!/usr/bin/env bash
# 第16章：キューの設定、Kubernetes で作った集計と CSV の合計、行き詰まりなしで終わったジョブを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
k() { kubectl --context kind-shiosai-a "$@"; }
queues=$(k get --raw /api/v1/namespaces/yunikorn/services/yunikorn-service:9080/proxy/ws/v1/partition/default/queues |
  python3 -c 'import json, sys; print(*sorted(q["queuename"] for q in json.load(sys.stdin)["children"]))')
ok "$queues" "root.analysis root.batch root.small" "キュー"
want=$(docker exec shiosai-client bash -c 'hdfs dfs -cat "/shiosai/orders/*.csv" 2>/dev/null' |
  awk -F, '$1 != "order_id" && $10 != "cancelled" {s += $6} END {printf "%d", s}')
got=$(k -n lakehouse logs -l spark-role=driver --tail=-1 | grep -oP '売上の合計 \K[0-9,]+' | tail -1 | tr -d ,)
ok "$got" "$want" "Kubernetes で作った集計の合計（円）"
ok "$(k -n lakehouse get pods -l lab=gang-on,spark-role=driver --field-selector=status.phase=Succeeded -o name | wc -l)" 4 "まとめて割り当てて、終わったジョブ"
exit $ng
