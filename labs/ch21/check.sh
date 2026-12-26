#!/usr/bin/env bash
# 第21章：止めて戻した後、複製と、決める人がそろっているかを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
here=$(cd "$(dirname "$0")/.." && pwd); run=$here/kafka/run.sh
ok "$("$run" kafka-topics --describe --under-replicated-partitions 2>/dev/null | grep -c Partition:)" 0 "複製が足りないパーティション"
ok "$("$run" kafka-metadata-quorum describe --replication 2>/dev/null | grep -cE 'Leader|Follower')" 3 "そろっているコントローラー"
ok "$(curl -s localhost:3000/api/search | grep -o 'Kafka の状態' | head -1)" "Kafka の状態" "Grafana の画面"
ok "$("$run" orders.py read "orders-check-$RANDOM" | grep -oP '読んだ \K[\d,]+')" 26,443 "orders-events の件数"
exit $ng
