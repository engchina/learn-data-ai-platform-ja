#!/usr/bin/env bash
# 第54章：AI に渡すリポジトリを二つ作る。正解と、レビューの例は入れない
#   ~/shiosai-review … 変える前と、変えた後の 2 つのコミット（レビューを頼む）
#   ~/shiosai-daily  … 変える前だけ（実装を頼む）
set -euo pipefail
cd "$(dirname "$0")"
for d in ~/shiosai-review ~/shiosai-daily; do
  [ ! -e "$d" ] || { echo "$d がすでにあります。名前を変えてから、もう一度実行します" >&2; exit 1; }
  mkdir "$d"
  git -C "$d" init -q -b main
  cp before/{sales.py,test_sales.py,send.sh} request.md "$d/"
  printf '__pycache__/\noutbox/\n*.db\n' > "$d/.gitignore"
  git -C "$d" add -A
  git -C "$d" commit -qm "日と店ごとの売上を表に入れる"
done
cp after/{sales.py,test_sales.py} ~/shiosai-review/
git -C ~/shiosai-review commit -qam "店の名前を付けて、毎朝送る"
echo "作りました：~/shiosai-review と ~/shiosai-daily"
