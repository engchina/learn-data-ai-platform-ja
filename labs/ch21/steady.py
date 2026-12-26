"""第21章：一定の速さで送り続け、途切れた時間と、欠けた数を調べる

    steady.py <トピック> <秒> [1 秒あたりの件数] [つなぐ設定（名前=値）…]
"""
import sys
import time
from collections import Counter, defaultdict
from statistics import median

from confluent_kafka import Consumer, Producer, TopicPartition

from conn import connect

numbers, extra = [a for a in sys.argv[2:] if "=" not in a], [a for a in sys.argv[2:] if "=" in a]
topic, seconds, rate = sys.argv[1], int(numbers[0]), int((numbers[1:] or [300])[0])
run = str(time.time_ns())
producer = Producer(connect("admin", "acks=all", "enable.idempotence=true", "linger.ms=5", *extra))
partitions = len(producer.list_topics(topic, 30).topics[topic].partitions)
delays, failed, last, gap = [], Counter(), {}, defaultdict(float)
begin, sent = time.time(), 0


def done(error, message):
    now, p = time.time(), message.partition()
    if error:
        failed[error.name()] += 1
        return
    delays.append(now - float(message.key()))
    gap[p] = max(gap[p], now - last.get(p, now))      # 同じパーティションで、前に届いてからの間
    last[p] = now


while (now := time.time()) < begin + seconds:
    if sent < (now - begin) * rate:
        producer.produce(topic, run, str(now), partition=sent % partitions, on_delivery=done)
        sent += 1
        producer.poll(0)
    else:
        producer.poll(0.002)
producer.flush(300)

consumer = Consumer(connect("admin", "group.id=trial-count", "enable.partition.eof=true", *extra))
consumer.assign([TopicPartition(topic, p, 0) for p in range(partitions)])
found, ended = Counter(), 0
while ended < partitions:
    message = consumer.poll(30)
    if message.error():
        ended += 1
    elif message.value().decode() == run:
        found[message.partition(), message.key()] += 1
n = sum(found.values())
print(f"送った {sent:,}  届いた {len(delays):,}  失敗 {sum(failed.values()):,} {dict(failed) or ''}  残っていた {n:,}  重なった {n - len(found):,}")
print(f"届くまで：中央値 {median(delays) * 1000:.0f} ミリ秒、最大 {max(delays):.1f} 秒")
print("いちばん長い途切れ：" + "、".join(f"{p} 番 {s:.1f} 秒" for p, s in sorted(gap.items())))
