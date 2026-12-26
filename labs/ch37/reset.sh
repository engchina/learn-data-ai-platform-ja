#!/usr/bin/env bash
# 第37・38章：仕様から作った表と、DAG の実行の記録と、プールを消す。--list は対象の表示だけ
# 第33章の mart.daily_gmv は、11 月の分だけに戻し、DAG の daily_gmv を動く状態に戻す
set -euo pipefail
cd "$(dirname "$0")/../.."
names=$(sed -n 's/^name: //p' labs/dataspec/specs/*.yaml | grep -vx daily_gmv; echo shared_day_category)
if [ "${1:-}" = --list ]; then
  for n in $names; do echo "  表 mart.$n"; done
  echo "  表 mart.daily_gmv の 10 月までの分"; echo "  名前空間 mart_check"
  echo "  DAG datasets の実行の記録、プール datasets"; exit
fi
sql="DELETE FROM mart.daily_gmv WHERE day < '2026-11-01'; CREATE NAMESPACE IF NOT EXISTS mart_check;"
for n in $names daily_gmv; do sql+=" DROP TABLE IF EXISTS mart_check.$n;"; done
for n in $names; do sql+=" DROP TABLE IF EXISTS mart.$n;"; done
labs/lakehouse/sql.sh "$sql DROP NAMESPACE mart_check"
af=labs/airflow/af.sh
$af dags pause datasets >/dev/null || true
$af dags delete -y datasets >/dev/null || true
$af pools delete datasets >/dev/null || true
$af dags unpause daily_gmv >/dev/null
echo "消しました"
