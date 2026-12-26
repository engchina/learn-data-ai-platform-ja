#!/usr/bin/env bash
# 第54章：埋め込んだ問題が本当に起きること、直した版では起きないこと、例の形を確かめる
cd "$(dirname "$0")"
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
ok "$(python3 prove.py after | grep -c '^NG')" 8 "差分で起きる問題"
ok "$(python3 prove.py answer | grep -c '^OK')" 8 "直した版で、期待どおりの場面"
ok "$(python3 mutate.py answer | grep -c '^気付いた')" 4 "直した版のテストが気付く誤り"
ok "$(python3 match.py review/second.txt | grep -o '見つけたのは.*')" "見つけたのは 8 件" "直した指摘"
ok "$(python3 form.py review/second.txt)" "形はそろっています" "直した指摘"
ok "$(python3 plan.py >/dev/null && echo そろっている)" そろっている "90 日の計画の項目と章の題"
exit $ng
