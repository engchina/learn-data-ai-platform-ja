#!/usr/bin/env bash
# 第6章：DataNode が 3 台動き、足りない複製がなく、載せたファイルの大きさが手元と同じかを確かめる
set -uo pipefail
cd "$(dirname "$0")/../.."
hdfs() { docker exec -i shiosai-client hdfs "$@" 2>/dev/null; }
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
report=$(hdfs dfsadmin -report)
ok "$(grep -oP 'Live datanodes \(\K\d+' <<<"$report")" 3 "動いている DataNode"
ok "$(grep -m1 -oP 'Under replicated blocks: \K\d+' <<<"$report")" 0 "複製が足りないブロック"
ok "$(hdfs dfs -count /shiosai/orders | awk '{print $2}')" 91 "注文のファイルの数"
for m in 09 10 11; do
  ok "$(hdfs dfs -stat %b /shiosai/clicks/2026-$m.jsonl)" "$(cat data/out/medium/clicks/2026-$m-*.jsonl | wc -c)" "clicks/2026-$m.jsonl のバイト数"
done
exit $ng
