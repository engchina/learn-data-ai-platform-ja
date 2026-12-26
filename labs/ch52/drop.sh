#!/usr/bin/env bash
# 試しの表を、中身を片付けてから消す：drop.sh <表…>
# このカタログでは、DROP TABLE だけだと、RustFS のファイルが残る。先に、行と古い版を消す
set -euo pipefail; cd "$(dirname "$0")/../.."
utc="SET spark.sql.session.timeZone=UTC; "
labs/lakehouse/sql.sh "$(printf 'DELETE FROM %s; ' "$@")" >/dev/null; sleep 2
now=$(date -u +'%Y-%m-%d %H:%M:%S'); sql=$utc
for t in "$@"; do
  sql+="CALL shiosai.system.expire_snapshots(table => '$t', older_than => TIMESTAMP '$now', retain_last => 1); DROP TABLE $t; "
done
labs/lakehouse/sql.sh "$sql" >/dev/null; echo "消した表：$#"
