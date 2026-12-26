#!/usr/bin/env bash
# 第6章：動いている DataNode の数と、複製が足りないブロックの数を、10 秒ごとに表示する
#   labs/ch06/watch.sh <回数>
echo "経過(秒)  動いている  止まった  複製不足  複製の途中"
for i in $(seq 0 "$1"); do
  curl -s 'http://localhost:9870/jmx?qry=Hadoop:service=NameNode,name=FSNamesystem*' | python3 -c "
import json, sys
v = {}
for b in json.load(sys.stdin)['beans']:
    v.update(b)
print(f\"{$i * 10:>7}{v['NumLiveDataNodes']:>12}{v['NumDeadDataNodes']:>10}{v['LowRedundancyBlocks']:>10}{v['PendingReplicationBlocks']:>10}\")"
  [ "$i" = "$1" ] || sleep 10
done
