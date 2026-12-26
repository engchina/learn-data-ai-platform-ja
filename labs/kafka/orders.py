"""注文のイベントを、登録したスキーマの Avro で送り、読む

    orders.py send [--every 秒] [-c 名前=値]… < 注文のイベント（JSON）
    orders.py read <グループ> [-c 名前=値]…
"""
import argparse
import json
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone

from confluent_kafka import Consumer, KafkaError, Producer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroDeserializer, AvroSerializer
from confluent_kafka.serialization import MessageField, SerializationContext

from conn import connect

parser = argparse.ArgumentParser()
parser.add_argument("mode", choices=["send", "read"])
parser.add_argument("group", nargs="?", default="orders-check")
parser.add_argument("--every", type=float, default=0, help="1 件ごとに待つ秒数")
parser.add_argument("-c", action="append", default=[])
a = parser.parse_args()
lines = sys.stdin.readlines() if a.mode == "send" else []      # 先に全部受け取る
TOPIC, JST = "orders-events", timezone(timedelta(hours=9))
registry = SchemaRegistryClient({"url": "http://registry:8081"})
where = SerializationContext(TOPIC, MessageField.VALUE)

if a.mode == "send":
    # 送る係は、スキーマを勝手に登録しない。登録済みの、いちばん新しい版を使う
    encode = AvroSerializer(registry, conf={"auto.register.schemas": False, "use.latest.version": True})
    producer = Producer(connect("orders-writer", "acks=all", "enable.idempotence=true",
                                "partitioner=murmur2_random", "linger.ms=20", *a.c))
    results = Counter()
    for line in lines:
        event = json.loads(line)
        event.pop("arrived_at")
        event["event_time"] = datetime.fromisoformat(event["event_time"]).replace(tzinfo=JST)
        while True:
            try:
                producer.produce(TOPIC, encode(event, where), str(event["order_id"]),
                                 on_delivery=lambda error, _: results.update([error.name() if error else "届いた"]))
                break
            except BufferError:
                producer.poll(0.1)
        producer.poll(0)
        until = time.time() + a.every
        while (rest := until - time.time()) > 0:      # 待つ間も、届いた知らせを受け取る
            producer.poll(rest)
    left = producer.flush(60)
    print("、".join(f"{k} {n:,} 件" for k, n in results.items()))
    if left or set(results) - {"届いた"}:
        raise SystemExit(f"届いたと確かめられなかった注文が、{len(lines) - results['届いた']:,} 件あります")
else:
    decode = AvroDeserializer(registry)
    consumer = Consumer(connect("orders-reader", f"group.id={a.group}", "auto.offset.reset=earliest",
                                "enable.auto.commit=false", "enable.partition.eof=true", *a.c))
    consumer.subscribe([TOPIC])
    ids, types, amount, size, ended = set(), Counter(), 0, 0, set()
    while not consumer.assignment() or len(ended) < len(consumer.assignment()):
        message = consumer.poll(1)
        if message is None:
            continue
        if message.error():
            if message.error().code() != KafkaError._PARTITION_EOF:
                raise SystemExit(f"読めません：{message.error().name()}")
            ended.add(message.partition())
            continue
        size += len(message.value())
        event = decode(message.value(), where)
        types[event["type"]] += 1
        if event["event_id"] not in ids and event["type"] == "placed":
            amount += event["total_amount"]
        ids.add(event["event_id"])
    if ids:
        consumer.commit(asynchronous=False)
    consumer.close()
    n = sum(types.values())
    print(f"読んだ {n:,} 件（種類 {len(ids):,}）、中身は平均 {size / max(n, 1):.0f} バイト")
    print("、".join(f"{k} {v:,}" for k, v in sorted(types.items())), f"　注文の合計 {amount:,} 円")
