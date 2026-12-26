#!/usr/bin/env bash
# 第4章：エージェントに渡すリポジトリを作る。入れるのはログの写しと、権限の設定だけ。
# 正解（answers.json）と指示（prompts/）は、エージェントから見えないように入れない。
#   bash labs/ch04/setup.sh ~/shiosai-tools
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
from=$here/../../data/out/small
to=${1:?作る場所を指定します}
[ -d "$from/clicks" ] || { echo "先に ./labctl data small を実行します" >&2; exit 1; }
[ ! -e "$to" ] || { echo "$to がすでにあります。名前を変えてから、もう一度実行します" >&2; exit 1; }
mkdir -p "$to/data"
cp -r "$here/start/.claude" "$here/start/.gitignore" "$to/"
cp -r "$from/clicks" "$from/order_events" "$to/data/"
git -C "$to" init -q -b main
echo "作りました：$to"
