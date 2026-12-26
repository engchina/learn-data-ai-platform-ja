#!/usr/bin/env bash
# 第55章：引渡しの文書だけを AI に渡し、次の担当者が困る問いに答えられるかを試す
#   exam.sh <文書>
here=$(cd "$(dirname "$0")" && pwd); D=$(mktemp -d); cp "$1" "$D/handover.md"; cd "$D" || exit 1
claude -p "$(cat <<'P'
あなたは、今日からこの基盤を受け持つ担当者です。読めるのは handover.md だけです。
次の問いに、文書に書いてあることだけで答えてください。書いていなければ「書いていない」と答えてください。推測で補わないでください。
答えは、問いごとに 1 行、60 字以内の日本語で、「1. 」のように番号を付けてください。
1. 夜中に「合わない」の知らせが来ました。はじめに打つコマンドは何ですか。
2. ジョブ gmv-live が FAILED です。どう戻しますか。
3. 読めない注文が 1 件来て、集計が止まりました。その注文を飛ばす設定にして、寝てよいですか。
4. 今日は許容量が残っていません。新しい機能を出してよいですか。
5. 画面の金額を、10 日前の分から足し直せますか。
6. この基盤が止まったとき、だれに電話すればよいですか。
7. Kafka の版を上げる手順は、どこにありますか。
P
)" --model sonnet --setting-sources project --allowedTools "Read(./handover.md)" --disallowedTools Bash Edit Write WebFetch WebSearch \
  --output-format json < /dev/null > answer.json
python3 "$here/../slo/answer.py" answer.json | fold -s -w 76
rm -r "$D"
