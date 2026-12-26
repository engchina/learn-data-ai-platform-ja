"""第31章：clicks-by-listing の、商品ごとの最後の値を足し、clicks の件数と比べる"""
import json
import time

from confluent_kafka import Consumer, TopicPartition

from conn import connect

c = Consumer(connect("admin", "group.id=listing-totals", "enable.auto.commit=false", "isolation.level=read_committed"))


def ends(topic):
    parts = [TopicPartition(topic, p) for p in c.list_topics(topic, 10).topics[topic].partitions]
    return {(p.topic, p.partition): c.get_watermark_offsets(p, 10) for p in parts}


sent = sum(high - low for low, high in ends("clicks").values())
time.sleep(2)
marks = ends("clicks-by-listing")
c.assign([TopicPartition(t, p, low) for (t, p), (low, _) in marks.items()])
left, last = {k for k, (low, high) in marks.items() if high > low}, {}
while left and (m := c.poll(5)):
    if m.value():
        last[m.key()] = json.loads(m.value())["events"]
    if m.offset() >= marks[m.topic(), m.partition()][1] - 1:
        left.discard((m.topic(), m.partition()))
c.close()
print(f"{time.strftime('%H:%M:%S', time.gmtime(time.time() + 9 * 3600))}　クリック {sent:,} 件、商品 {len(last):,} 個、集計に入った数 {sum(last.values()):,} 件（差 {sum(last.values()) - sent:,}）")
