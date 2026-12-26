#!/usr/bin/env bash
# 第55章：組み立て直したクラスターで、第49〜51章の検査が通り、画面が注文を一度ずつ数えているかを確かめる
cd "$(dirname "$0")/../.." || exit 1
. labs/ch55/env.sh
ng=0
for n in 49 50 51; do bash labs/ch$n/check.sh > /tmp/ch55-check || ng=1; echo "$(grep -c ^OK /tmp/ch55-check) 項目 OK、$(grep -c ^NG /tmp/ch55-check) 項目 NG：第$n章"; done
read -r all kinds shown < <(labs/ch55/count.sh | tr -d ',' | grep -oE '[0-9]+ 件|種類 [0-9]+' | tr -dc '0-9\n' | head -3 | tr '\n' ' ')
gap=$((shown - kinds)); [ ${gap#-} -le 5 ] && echo "OK  画面の注文と、注文番号の種類の差：$gap（数える間に届く分）" || { echo "NG  画面の注文と、注文番号の種類の差：$gap"; ng=1; }
exit $ng
