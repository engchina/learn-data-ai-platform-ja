#!/usr/bin/env bash
# 第15章：表の件数を CSV と照らし、閲覧用の利用者が、読めるもの・書けないものを確かめる
cd "$(dirname "$0")/../.."
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
sql() { labs/lakehouse/sql.sh "$@"; }
want=$(for f in sellers listings users; do python3 -c "
import csv, sys; print(sum(1 for _ in csv.reader(open(sys.argv[1], encoding='utf-8'))) - 1)" data/out/medium/$f.csv; done | xargs)
got=$(sql "SELECT (SELECT count(*) FROM market.sellers) a, (SELECT count(*) FROM market.listings) b, (SELECT count(*) FROM internal.users) c" | tail -1 | xargs)
ok "$got" "$want" "出品者、出品、利用者の件数"
ok "$(sql -u viewer "SELECT count(*) FROM market.listings" | tail -1)" "$(cut -d' ' -f2 <<<"$want")" "viewer が読んだ出品の件数"
refused() { sql -u viewer "$1" 2>&1 | grep -qE "not authorized|Access Denied" && echo 断られる || echo 通る; }
ok "$(refused "DELETE FROM market.sellers")" 断られる "viewer が market.sellers を消す"
ok "$(refused "SELECT * FROM internal.users LIMIT 1")" 断られる "viewer が internal.users を読む"
exit $ng
