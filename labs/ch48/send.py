"""出品の変更（JSON の行）を、Kafka の listings-changes に送る。キーは出品の番号"""
import json
import sys
from collections import Counter

from confluent_kafka import Producer

from common import kafka

producer, results = Producer(kafka("listings-writer", acks="all", enable_idempotence="true", linger_ms="20")), Counter()
for line in sys.stdin:
    while True:
        try:
            producer.produce("listings-changes", line.strip().encode(), str(json.loads(line)["listing_id"]),
                             on_delivery=lambda error, _: results.update([error.name() if error else "届いた"]))
            break
        except BufferError:
            producer.poll(0.1)
    producer.poll(0)
producer.flush(60)
print("、".join(f"{k} {n:,} 件" for k, n in results.items()))
