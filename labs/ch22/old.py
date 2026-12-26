"""第22章：新しいイベントと古いイベントを読み、最初の 1 件が届くまでの時間と、続けて読む速さを比べる

    labs/kafka/run.sh labs/ch22/old.py <トピック>
"""
import statistics
import sys
import time

from conn import connect
from confluent_kafka import Consumer, TopicPartition

topic, COUNT = sys.argv[1], 100_000
c = Consumer(connect("admin", "group.id=trial-old", "enable.auto.commit=false"))


def read(partition, offset):
    """offset から COUNT 件読む。(最初の 1 件までの秒, 1 秒の件数) を返す"""
    c.assign([TopicPartition(topic, partition, offset)])
    began, first, n = time.monotonic(), None, 0
    while n < COUNT:
        for m in c.consume(5000, 0.1):
            if m.error():
                raise SystemExit(m.error())
            first = first or time.monotonic()
            n += 1
    return first - began, n / (time.monotonic() - began)


ends = [c.get_watermark_offsets(TopicPartition(topic, p), timeout=20)[1] for p in range(6)]
read(0, ends[0] - COUNT)                                     # つなぎ始めの分は、数えない
for label, at in (("古い（RustFS）      ", lambda p: 0), ("同じ所をもう一度    ", lambda p: 0), ("新しい（ブローカー）", lambda p: ends[p] - COUNT)):
    runs = [read(p, at(p)) for p in range(6)]
    print(f"{label}  最初の 1 件まで {statistics.median(r[0] for r in runs) * 1000:5,.0f} ミリ秒  1 秒に {statistics.median(r[1] for r in runs):9,.0f} 件")
