"""索引のサービスが、トピックの終わりまで処理するのを待つ。かかった秒数を書く"""
import time

from confluent_kafka import Consumer, TopicPartition

from common import kafka

consumer, began = Consumer(kafka("listings-reader", group_id="rag-indexer")), time.time()
parts = [TopicPartition("listings-changes", p) for p in range(6)]
while True:
    left = sum(consumer.get_watermark_offsets(p, timeout=10)[1] - max(p.offset, 0) for p in consumer.committed(parts, timeout=10))
    if not left:
        break
    time.sleep(1)
print(f"残り 0 件（{time.time() - began:.0f} 秒待った）")
