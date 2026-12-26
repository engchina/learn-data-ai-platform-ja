#!/usr/bin/env bash
# 第41章：四つの場面で、同じ SQL を打つ。見え方の違いを並べる
q() { echo "● $1"; shift; "$(dirname "$0")/../governance/q.sh" "$@"; }
sql="SELECT user_id, name, birth_year, prefecture FROM internal.users WHERE user_id IN (1, 15) ORDER BY 1"
q "analyst" -u analyst "$sql"
q "support、目的なし" -u support "$sql"
q "support、目的 inquiry" -u support -p inquiry "$sql"
q "accountant" -u accountant "$sql"
