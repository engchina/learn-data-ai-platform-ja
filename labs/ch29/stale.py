"""第29章：累計が注文のイベントの数と合わない店を探し、その店の、最後の三つの書き込みを出す"""
import json
import time
from collections import Counter, defaultdict

from confluent_kafka import Consumer, TopicPartition
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroDeserializer
from confluent_kafka.serialization import MessageField, SerializationContext

from conn import connect

c = Consumer(connect("admin", "group.id=orders-stale", "enable.auto.commit=false", "isolation.level=read_committed"))
decode = AvroDeserializer(SchemaRegistryClient({"url": "http://registry:8081"}))


def read(topic):
    ends = {p: c.get_watermark_offsets(TopicPartition(topic, p), 10) for p in c.list_topics(topic, 10).topics[topic].partitions}
    c.assign([TopicPartition(topic, p, low) for p, (low, _) in ends.items()])
    left = {p for p, (low, high) in ends.items() if high > low}
    while left and (m := c.poll(5)):
        yield m
        if m.offset() >= ends[m.partition()][1] - 1:
            left.discard(m.partition())


sent, written = Counter(), defaultdict(list)
for m in read("orders-events"):
    sent[decode(m.value(), SerializationContext("orders-events", MessageField.VALUE))["seller_id"]] += 1
for m in read("sales-by-seller"):
    body = json.loads(m.value())
    written[int.from_bytes(m.key(), "big")].append(f"{time.strftime('%H:%M:%S', time.gmtime(m.timestamp()[1] / 1000 + 9 * 3600))} に {body['events']} 件")
    written[int.from_bytes(m.key(), "big")][:-3] = []
    sent[int.from_bytes(m.key(), "big"), "last"] = body["events"]
wrong = [s for s in list(sent) if isinstance(s, int) and sent[s] != sent[s, "last"]]
print(f"合わない店：{len(wrong)}")
for s in wrong[:4]:
    print(f"  店 {s}：イベント {sent[s]} 件　書き込みは、" + " → ".join(written[s]))
