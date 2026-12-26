#!/usr/bin/env bash
# 小さい書き込みを重ねた試しの表 market.cost_try を作り、古い版を片付ける
#   versions.sh make <回数> | clean | rows      消すのは drop.sh
set -euo pipefail; cd "$(dirname "$0")/../.."
q() { labs/lakehouse/sql.sh "$@"; }
now() { date -u +'%Y-%m-%d %H:%M:%S'; }
case "$1" in
make)   # orders_stream の 100 行を、回数だけ書き足す。一回ごとに、版が一つできる
  sql="SET spark.sql.session.timeZone=UTC; CREATE TABLE market.cost_try USING iceberg AS SELECT * FROM market.orders_stream LIMIT 100; "
  for _ in $(seq 2 "$2"); do sql+="INSERT INTO market.cost_try SELECT * FROM market.orders_stream LIMIT 100; "; done
  q "$sql" >/dev/null; echo "書き込み $2 回" ;;
clean)
  q "SET spark.sql.session.timeZone=UTC; CALL shiosai.system.rewrite_data_files(table => 'market.cost_try');
     ALTER TABLE market.cost_try SET TBLPROPERTIES ('write.metadata.delete-after-commit.enabled' = 'true', 'write.metadata.previous-versions-max' = '1');
     CALL shiosai.system.rewrite_manifests('market.cost_try');" >/dev/null
  sleep 2
  q "SET spark.sql.session.timeZone=UTC; CALL shiosai.system.expire_snapshots(table => 'market.cost_try', older_than => TIMESTAMP '$(now)', retain_last => 1);" |
    awk 'END {print "消したファイル：データ " $1 "、マニフェスト " $4 "、マニフェストの一覧 " $5}' ;;
rows) q "SELECT count(*) AS rows, (SELECT count(*) FROM market.cost_try.snapshots) AS snapshots FROM market.cost_try" ;;
esac
