#!/usr/bin/env bash
# 索引のサービスが、受けた変更をどう扱ったか。引数があれば、その出品のいまの内容も見る
db() { "$(dirname "$0")/db.sh" -P border=0 -P footer=off "$@" | sed '/^$/d'; }
"$(dirname "$0")/run.sh" wait.py >/dev/null
db -c 'SELECT sum(received) AS 受けた, sum(old) AS 捨てた, sum(embedded) AS 埋め込んだ, sum(written) AS 書いた FROM index_counts'
[ -z "$1" ] || db -c "SELECT listing_id AS 出品, version AS 版, deleted AS 消した, price AS 値段, title AS 名前 FROM listings WHERE listing_id = $1"
