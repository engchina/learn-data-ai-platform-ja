#!/usr/bin/env bash
# カタログ shiosai の表に、Spark から SQL を打つ
#   labs/lakehouse/sql.sh "SELECT ..."             利用者 spark（書ける）
#   labs/lakehouse/sql.sh -u viewer "SELECT ..."   利用者 viewer（market を読むだけ）
#   labs/lakehouse/sql.sh labs/ch15/load.sql       ファイルの SQL
set -uo pipefail
user=spark; [ "$1" = -u ] && { user=$2; shift 2; }
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
[ -f "$1" ] && sql=$(cat "$1") || sql=$1
credential=$(k get secret "polaris-$user" -o go-template='{{.data.credential | base64decode}}') || exit 1
errors=$(mktemp); trap 'rm -f "$errors"' EXIT
# 認証情報は標準入力で渡す。コマンドの引数に書くと、プロセスの一覧から見える
k exec -i deploy/spark-client -- bash -c '
  umask 077; d=$(mktemp -d); trap "rm -rf $d" EXIT; cd "$d"; cat > conf
  /opt/spark/bin/spark-sql --properties-file conf -e "$1"' _ "$sql" 2>"$errors" <<X |
spark.master                                local[4]
spark.driver.memory                         2g
spark.ui.enabled                            false
spark.sql.cli.print.header                  true
spark.sql.catalogImplementation             in-memory
spark.sql.defaultCatalog                    shiosai
spark.sql.extensions                        org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions
spark.sql.catalog.shiosai                   org.apache.iceberg.spark.SparkCatalog
spark.sql.catalog.shiosai.type              rest
spark.sql.catalog.shiosai.uri               http://polaris:8181/api/catalog
spark.sql.catalog.shiosai.warehouse         shiosai
spark.sql.catalog.shiosai.scope             PRINCIPAL_ROLE:ALL
spark.sql.catalog.shiosai.header.X-Iceberg-Access-Delegation  vended-credentials
spark.sql.catalog.shiosai.credential        $credential
X
  grep -v '^Response code$' | column -t -s $'\t'
[ "${PIPESTATUS[0]}" = 0 ] || {     # いちばん奥の原因を、一行だけ表示する
  grep -E "^\[[A-Z_.]+\]|^Caused by|Error|Exception" "$errors" | grep -E "^Caused by|^\[" | tail -1 > "$errors.1"
  [ -s "$errors.1" ] || grep -E "Error|Exception" "$errors" | head -1 > "$errors.1"
  sed -E 's/^Caused by: //; s/ with activated .* is not/ is not/; s/([a-z0-9]*\.)*([A-Za-z]*Exception:)/\2/; s/, Request ID.*/)/' "$errors.1" | cut -c1-300
  rm -f "$errors.1"; exit 1; }
