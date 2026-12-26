#!/usr/bin/env bash
# 第40章：検査と関係の知らせを外し、Marquez（名前空間 lineage）を消す。--list は対象の表示だけ。mart の表と注文は残す
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${1:-}" = --list ]; then
  echo "  名前空間 lineage（Marquez と、集まった関係）"; echo "  DAG redo の実行の記録、表に残った枝 audit_…"
  echo "  data/out/ch40"; echo "  DAG datasets は、検査なしの形（第38章）に戻す"; exit
fi
labs/dataspec/ds.sh build --share --bundle
labs/airflow/deploy.sh
labs/airflow/af.sh dags pause redo >/dev/null || true
labs/airflow/af.sh dags delete -y redo >/dev/null || true
kubectl --context kind-shiosai-a delete namespace lineage --ignore-not-found
sql="ALTER TABLE market.orders DROP BRANCH IF EXISTS audit_orders; "
for t in market.orders $(python3 -c "import json; print(*('mart.' + n for n in json.load(open('labs/airflow/jobs/datasets.json'))))"); do
  sql+="ALTER TABLE $t UNSET TBLPROPERTIES IF EXISTS ('write.wap.enabled'); "
done
labs/lakehouse/sql.sh "$sql"
rm -rf data/out/ch40
echo "戻しました"
