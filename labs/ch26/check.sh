#!/usr/bin/env bash
# 第26章：最後に動かしたジョブの答えと、書いた件数を確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
ok "$(mvn -B -f labs/flink/java/pom.xml test 2>&1 | grep -E 'Tests run:.*[0-9]$' | tail -1 | sed 's/.*Tests run/Tests run/')" "Tests run: 6, Failures: 0, Errors: 0, Skipped: 0" "単体テスト"
ok "$(python3 labs/ch26/answers.py | grep -c 正解と同じ)" 4 "正解と同じ数"
ok "$(labs/kafka/run.sh kafka-get-offsets --topic carts-abandoned | awk -F: '{n += $3} END {print n}')" 599950 "carts-abandoned の件数"
exit $ng
