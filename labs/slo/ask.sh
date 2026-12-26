#!/usr/bin/env bash
# 第50章：AI に、見るだけの権限で診断させる
#   ask.sh <答えのファイル>
here=$(cd "$(dirname "$0")" && pwd)
cd ~/shiosai-oncall || exit 1
prompt=$(cat <<'P'
流通総額の画面について、知らせが出ました。原因を調べてください。
- 使える道具は ./look.sh だけです。使い方は ./look.sh、手引きは runbook.md にあります。直す操作はできません。
- 見つけた事実と、推測を、分けて書いてください。確かめられなかったことは、そう書いてください。
- 答えは、次の形の日本語で、300 字以内です。
原因：（一文）
証拠：（見た値やログを、二つか三つ）
次にすること：（人がする操作を一つ。危険があれば、それも）
P
)
start=$(date +%s)
claude -p "$prompt" --model sonnet --setting-sources project --allowedTools "Bash(./look.sh *)" "Read(./runbook.md)" --disallowedTools Edit Write \
  --output-format json < /dev/null > "$1.json"
python3 "$here/answer.py" "$1.json" | fold -s -w 76
echo "（$(($(date +%s) - start)) 秒）"
