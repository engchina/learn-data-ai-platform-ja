"""トピックを、いまの終わりまで読んで数える

    read.py <利用者> <トピック> <グループ> [-c 名前=値]… [--id 重複を見る列]
"""
import argparse
import collections
import json
import time

from confluent_kafka import Consumer, KafkaError

from conn import connect

parser = argparse.ArgumentParser()
parser.add_argument("user")
parser.add_argument("topic")
parser.add_argument("group")
parser.add_argument("--id", default="event_id")
parser.add_argument("-c", action="append", default=[])
a = parser.parse_args()
consumer = Consumer(connect(a.user, f"group.id={a.group}", "auto.offset.reset=earliest", "enable.auto.commit=false", "enable.partition.eof=true", *a.c))
consumer.subscribe([a.topic])
total, ids, ended, began, first = collections.Counter(), collections.Counter(), set(), time.time(), None
while not first or len(ended) < len(consumer.assignment()):
    message = consumer.poll(30)
    if message is None:
        raise SystemExit("30 秒待っても、何も届きません")
    if message.error():
        if message.error().code() != KafkaError._PARTITION_EOF:
            raise SystemExit(f"読めません：{message.error().name()}")
        ended.add(message.partition())
        first = first or time.time()
        continue
    first = first or time.time()
    total[message.partition()] += 1
    ids[json.loads(message.value())[a.id]] += 1
seconds = time.time() - first
if total:
    consumer.commit(asynchronous=False)
consumer.close()
print(f"読んだ {sum(total.values()):,} 件、{a.id} の種類 {len(ids):,}、二度以上 {sum(n > 1 for n in ids.values()):,}（{seconds:.1f} 秒）")
