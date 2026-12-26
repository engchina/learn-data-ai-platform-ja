"""第20章：0 から順に番号を付けて送り、届いたと言われた数と、実際に残った数を比べる

    numbered.py send <トピック> <件数> [名前=値]…     合図を待って 1 秒で送り、結果を /tmp に残す
    numbered.py count <トピック>                      読み返して数える
"""
import json
import sys
import time
from collections import Counter
from pathlib import Path

from confluent_kafka import Consumer, Producer, TopicPartition

from conn import connect

mode, topic, *rest = sys.argv[1:]
memo = Path("/tmp") / topic

if mode == "send":
    count, *settings = rest
    acked = set()
    producer = Producer(connect("admin", "linger.ms=5", *settings))
    producer.list_topics(topic, 30)
    print("用意できた", flush=True)
    sys.stdin.readline()
    for i in range(int(count)):
        if i % 100 == 0:
            time.sleep(100 / int(count))
        producer.produce(topic, str(i), on_delivery=lambda e, m, i=i: e or acked.add(i))
        producer.poll(0)
    producer.flush(120)
    memo.write_text(json.dumps([int(count), sorted(acked)]))
else:
    count, acked = json.loads(memo.read_text())
    consumer = Consumer(connect("admin", "group.id=trial-count", "enable.partition.eof=true"))
    consumer.assign([TopicPartition(topic, 0, 0)])
    found = Counter()
    while (message := consumer.poll(30)) is not None and not message.error():
        found[int(message.value())] += 1
    lost, twice = len(set(acked) - set(found)), sum(found.values()) - len(found)
    print(f"送った {count:,}  届いた {len(acked):,}  "
          f"残った {sum(found.values()):,}  欠けた {lost:,}  重なった {twice:,}")
