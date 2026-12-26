#!/usr/bin/env bash
# 第22章：目標の速さで測った結果と、古い分を移したことと、元のデータが無事なことを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/.." && pwd); run=$here/kafka/run.sh
goal() { python3 -c '
import json, sys
r = json.load(open(sys.argv[1]))["まとめて-zstd|40"]
print("はい" if r["mb"] > 39 and r["p99"] <= 50 else r)' "$here/ch22/results.json"; }
ok "$(goal)" はい "1 秒に 40 MB を、p99 50 ミリ秒以内で送れる"
ok "$("$run" kafka-topics --describe --under-replicated-partitions 2>/dev/null | grep -c Partition:)" 0 "複製が足りないパーティション"
ok "$("$run" kafka-get-offsets --topic clicks | awk -F: '{ n += $3 } END { print n }')" 64184 "clicks の件数"
exit $ng
