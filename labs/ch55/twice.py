"""第55章：売出しの客の注文が、トピック orders-live に入ったか、二度入っていないかを数える。twice.py <始めの時刻（秒）。0 なら、全部を数えるだけ>"""
import collections
import json
import sys

from confluent_kafka import Consumer, TopicPartition

from conn import connect

consumer = Consumer(connect("admin", "group.id=ch55-twice", "enable.auto.commit=false"))
start = int(sys.argv[1]) * 1000
partitions = consumer.list_topics("orders-live").topics["orders-live"].partitions
begin = consumer.offsets_for_times([TopicPartition("orders-live", p, start) for p in partitions])
end = {p: consumer.get_watermark_offsets(TopicPartition("orders-live", p))[1] for p in partitions}
left = {b.partition for b in begin if 0 <= b.offset < end[b.partition]}
consumer.assign([b for b in begin if b.partition in left])
seen = collections.Counter()
while left:
    message = consumer.poll(10)
    if message is None or message.error():
        sys.exit(f"読めません：{message and message.error()}")
    if message.offset() < end[message.partition()]:
        seen[json.loads(message.value())["order_id"]] += 1
    if message.offset() + 1 >= end[message.partition()]:
        left.discard(message.partition())
if not start:
    sys.exit(print(f"トピックの注文 {seen.total():,} 件、注文番号の種類 {len(seen):,}"))
rush = [n for i, n in seen.items() if i >= start]      # 売出しの客（rush.py）の番号は、始めた時刻から作る
print(f"売出しの客の注文で、トピックに入ったもの：{len(rush):,} 件。二度以上入ったもの：{sum(n > 1 for n in rush):,} 件")
