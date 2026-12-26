"""第29章：トピック sales-by-seller を読み、店ごとの最後の値を足して、注文のイベントの件数と比べる

    totals.py [gap <何分前から> [<止めた時刻> <戻した時刻>]]    gap を付けると、書き込みが途切れたいちばん長い時間も出す
"""
import json
import sys
import time

from confluent_kafka import Consumer, TopicPartition

from conn import connect

c = Consumer(connect("admin", "group.id=orders-totals", "enable.auto.commit=false", "isolation.level=read_committed"))


def ends(topic):
    parts = [TopicPartition(topic, p) for p in c.list_topics(topic, 10).topics[topic].partitions]
    return {(p.topic, p.partition): c.get_watermark_offsets(p, 10) for p in parts}


sent = sum(high for _, high in ends("orders-events").values())
time.sleep(2)
marks = ends("sales-by-seller")
c.assign([TopicPartition(t, p, low) for (t, p), (low, _) in marks.items()])
left = {k for k, (low, high) in marks.items() if high > low}
last, times = {}, []
while left:
    m = c.poll(5)
    if m is None:
        break
    last[m.key()] = json.loads(m.value())
    times.append(m.timestamp()[1])
    if m.offset() >= marks[m.topic(), m.partition()][1] - 1:
        left.discard((m.topic(), m.partition()))
c.close()
events = sum(v["events"] for v in last.values())
versions = {}
for v in last.values():
    versions[v["version"]] = versions.get(v["version"], 0) + 1
print(f"注文のイベント {sent:,} 件、累計に入った数 {events:,} 件（差 {events - sent:,}）")
print(f"金額の合計 {sum(int(v['amount']) for v in last.values()):,} 円、取消し {sum(v.get('cancelled', 0) for v in last.values()):,} 件、"
      + "、".join(f"{k} 版が書いた店 {n:,}" for k, n in sorted(versions.items())))
if sys.argv[1:2] == ["gap"]:
    since = (time.time() - float(sys.argv[2]) * 60) * 1000
    times = sorted(t for t in times if t > since)
    long, at = max(((b - a, a) for a, b in zip(times, times[1:])), default=(0, since))
    print(f"書き込みが途切れた、いちばん長い時間 {long / 1000:.1f} 秒（{time.strftime('%H:%M:%S', time.gmtime(at / 1000 + 9 * 3600))} から）")
    if len(sys.argv) > 4:
        stop, back = float(sys.argv[3]), float(sys.argv[4])
        again = (at + long) / 1000
        when = f"戻す {back - again:.0f} 秒前" if again < back - 1 else "戻した後。止めていた時間が短く、復旧の時間は測れていない"
        print(f"書き込みが戻ったのは、止めてから {again - stop:.0f} 秒後（zone-2 を{when}）")
