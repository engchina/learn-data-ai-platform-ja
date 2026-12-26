#!/usr/bin/env bash
# 第21章：パーティションごとの、リーダーと ISR を表示する   state.sh <トピック>
"$(dirname "$0")/../kafka/run.sh" kafka-topics --describe --topic "$1" |
  awk -F'\t' '/Leader:/ { print "  " $3 "  " $4 "  " $5 "  " $6 "  " $7 }' | sed 's/Partition: //; s/Replicas/複製/; s/Leader/リーダー/; s/Isr/ISR/'
