#!/usr/bin/env bash
# 演習データから、グラフ market を作る
set -e; here=$(dirname "$0"); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
db() { kubectl --context kind-shiosai-a -n rag exec -i rag-db-0 -- "$@"; }
mkdir "$work/age"; python3 "$here/graph.py" "$work/age"
tar c -C "$work" age | db tar x -C /tmp
began=$SECONDS; "$here/db.sh" -o /dev/null < "$here/graph.sql"
db rm -r /tmp/age
echo "グラフを作りました（$((SECONDS - began)) 秒）"
"$here/db.sh" -P border=0 -P footer=off <<'SQL'
SELECT l.name AS 名前, CASE l.kind WHEN 'v' THEN '点' ELSE '辺' END AS 種類,
       to_char(c.reltuples, 'FM9,999,999') AS 数
  FROM ag_catalog.ag_label l JOIN pg_class c ON c.oid = l.relation
 WHERE l.name NOT LIKE '\_ag%' ORDER BY l.kind DESC, l.id;
SQL
