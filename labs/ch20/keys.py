"""第20章：注文のイベントを、キーを変えて送り、偏りと、注文ごとの順番が守られるかを数える

    keys.py < 注文のイベント
"""
import json
import sys
from collections import Counter, defaultdict

from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient, NewPartitions, NewTopic

from conn import connect

events = [json.loads(line) for line in sys.stdin]
admin = AdminClient(connect("admin"))


def topic(name, partitions=6):
    for f in admin.create_topics([NewTopic(name, partitions, 3)]).values():
        f.result()


def send(name, key, partitioner="murmur2_random"):
    """送って、イベントごとに、入ったパーティションを返す"""
    placed = [None] * len(events)
    producer = Producer(connect("admin", "acks=all", "enable.idempotence=true", f"partitioner={partitioner}"))
    for i, event in enumerate(events):
        def done(error, message, i=i):
            placed[i] = message.partition()
        producer.produce(name, json.dumps(event), str(event[key]) if key else None, on_delivery=done)
        producer.poll(0)
    producer.flush()
    return placed


def split(placed):
    """二つ以上のパーティションに分かれた注文の数"""
    where = defaultdict(set)
    for event, p in zip(events, placed):
        where[event["order_id"]].add(p)
    return sum(len(p) > 1 for p in where.values())


print("キー       パーティションごとの件数（0〜5）              最大÷平均  分かれた注文")
for label, key in (("なし", None), ("seller_id", "seller_id"), ("order_id", "order_id")):
    name = f"trial-key-{label.replace('なし', 'none')}"
    topic(name)
    placed = send(name, key)
    n = Counter(placed)
    counts = " ".join(f"{n[p]:6,}" for p in range(6))
    print(f"{label:<{9 if label.isascii() else 7}}  {counts}  {max(n.values()) * 6 / len(events):8.2f}  {split(placed):10,}")

before = {e["order_id"]: p for e, p in zip(events, placed)}
admin.create_partitions([NewPartitions(name, 8)])[name].result()
after = {e["order_id"]: p for e, p in zip(events, send(name, "order_id"))}
print(f"6 個を 8 個に増やした後、行き先の変わった注文：{sum(before[o] != after[o] for o in before) / len(before):.0%}")
topic("trial-key-crc")
crc = {e["order_id"]: p for e, p in zip(events, send("trial-key-crc", "order_id", "consistent_random"))}
print(f"送る道具の既定の決め方（CRC32）で、行き先の違う注文：{sum(before[o] != crc[o] for o in before) / len(before):.0%}")
