#!/usr/bin/env bash
# 第48章：索引、グラフ、権限、回答を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
k() { kubectl --context kind-shiosai-a -n rag "$@"; }
sql() { labs/ch48/db.sh -At -F ' ' -c "$1"; }
ok "$(sql 'SELECT count(embedding) FROM listings')" 60000 "探せる出品"
ok "$(sql 'SELECT version, deleted FROM listings WHERE listing_id = 60001')" "5 t" "消した出品の版"
ok "$(sql "SELECT array_to_string(reloptions, ' ') FROM pg_class WHERE relname = 'listings_hnsw'")" "m=32 ef_construction=200" "HNSW の設定"
ok "$(sql 'SELECT count(*) FROM market."BOUGHT"')" 1000000 "グラフの、買った辺"
ok "$(sql "SELECT has_table_privilege('search', 'listings', 'INSERT'), has_table_privilege('search', 'listings', 'SELECT')")" "f t" "検索の利用者が、書けるか、読めるか"
ok "$(k get deploy answer -o yaml | grep -c secret)" 0 "回答のサービスが持つ Secret"
ok "$(labs/ch48/run.sh ask.py '返品は、届いた日から何日以内まで受け付けますか。' | grep -o '14日' | head -1)" 14日 "返品の期限の答え"
exit $ng
