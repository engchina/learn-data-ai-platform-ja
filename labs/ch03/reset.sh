#!/usr/bin/env bash
# 第3章：作った演習データ（data/out/ の small・medium・large）を消す。--list は対象の表示だけ
set -euo pipefail
cd "$(dirname "$0")/../../data"
for scale in small medium large; do
  # answers.json は最後に書かれる。作りかけも対象にするため、ディレクトリの有無で見る
  [ -d "out/$scale" ] || continue
  if [ "${1:-}" = --list ]; then
    echo "  data/out/$scale（$(du -sh "out/$scale" | cut -f1)）"
  else
    rm -rf -- "out/$scale"
    echo "data/out/$scale を消しました"
  fi
done
