"""第24章：番号を付けたイベントを送る係と、受け取る係。どちらの拠点でも動く

    app.py send  <a|b> <秒>    続きの番号から、1 秒に 200 件送る。届いた番号を残す
    app.py read  <a|b> <秒>    グループ trial-dr で受け取り、処理した番号を残す
    app.py delay <件数>        A へ送り、B に現れるまでの時間を測る
    app.py same  <トピック…>   A と B の中身を、パーティションごとに比べる
    app.py report [back]       送った番号と、処理した番号を突き合わせる。back は、A へ戻した後
    app.py rescue              A に残っていて、B に無い分を、B へ送る
    app.py clear               残した番号を消す
"""
import hashlib
import os
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from threading import Thread

from confluent_kafka import Consumer, Producer, TopicPartition

from conn import connect

LOG = Path("/tmp/dr")
LOG.mkdir(exist_ok=True)
TOPIC, RATE = "trial-dr", 200
B = ["bootstrap.servers=shiosai-b-1:9092,shiosai-b-2:9092,shiosai-b-3:9092", "security.protocol=PLAINTEXT"]


def site(name, *settings):
    return connect("admin", *(B if name == "b" else []), *settings)


def lines(name):
    """「番号 時刻」の行を読む"""
    f = LOG / name
    return [(int(n), float(t)) for n, t in (row.split() for row in f.read_text().splitlines())] if f.exists() else []


def send(name, seconds):
    producer = Producer(site(name, "acks=all", "enable.idempotence=true", "linger.ms=5", "delivery.timeout.ms=10000", "request.timeout.ms=3000"))
    # 届いたと言われた番号の次から。言われなかった番号は、もう一度送る
    done = {n for f in ("sent-a", "sent-b") for n, _ in lines(f)}
    number = next(n for n in range(len(done) + 1) if n not in done)
    failed, count = [], 0
    with (LOG / f"sent-{name}").open("a") as out:
        def result(error, message):
            nonlocal count
            if error:
                failed.append(int(message.value()))
            else:
                out.write(f"{int(message.value())} {time.time()}\n")
                count += 1
        begin = time.time()
        while (now := time.time()) < begin + seconds and not failed:
            while number - len(done) < (now - begin) * RATE:
                if number not in done:
                    producer.produce(TOPIC, str(number), partition=number % 6, on_delivery=result)
                number += 1
            producer.poll(0.005)
        producer.flush(15)
    print(f"拠点 {name.upper()} へ送った：届いた {count:,} 件、届かなかった {len(failed):,} 件")


def read(name, seconds):
    consumer = Consumer(site(name, "group.id=trial-dr", "auto.offset.reset=earliest", "auto.commit.interval.ms=1000", "session.timeout.ms=10000"))
    consumer.subscribe([TOPIC])
    begin, count = time.time(), 0
    with (LOG / f"read-{name}").open("a") as out:
        while time.time() < begin + seconds:
            for m in consumer.consume(500, 0.2):
                if not m.error():
                    out.write(f"{int(m.value())} {time.time()}\n")
                    count += 1
    print(f"拠点 {name.upper()} で処理した：{count:,} 件", flush=True)
    # 相手の拠点が止まっていると、close は返ってこない。10 秒であきらめる
    closing = Thread(target=consumer.close, daemon=True)
    closing.start()
    closing.join(10)
    out.close()
    os._exit(0)


def whole(name, topic):
    """トピックの中身を、はじめから終わりまで読む"""
    consumer = Consumer(site(name, "group.id=trial-same", "enable.partition.eof=true"))
    parts = consumer.list_topics(topic, 20).topics[topic].partitions
    consumer.assign([TopicPartition(topic, p, 0) for p in parts])
    ended = 0
    while ended < len(parts):
        m = consumer.poll(30)
        if m is None:
            sys.exit(f"拠点 {name.upper()} から読めません")
        if m.error():
            ended += 1
        else:
            yield m
    consumer.close()


def everything(name, topic):
    """パーティションごとの、(件数, 中身の印)"""
    found = {}
    for m in whole(name, topic):
        one = found.setdefault(m.partition(), [0, hashlib.sha256()])
        one[0] += 1
        one[1].update(repr((m.key(), m.value(), m.timestamp())).encode())
    return {p: (n, h.hexdigest()) for p, (n, h) in found.items()}


def same(*topics):
    for topic in topics:
        a, b = everything("a", topic), everything("b", topic)
        print(f"{topic:<14} A {sum(n for n, _ in a.values()):>7,} 件  B {sum(n for n, _ in b.values()):>7,} 件  {'中身も順番も同じ' if a == b else '違う'}")


def delay(count):
    consumer = Consumer(site("b", "group.id=trial-delay", "enable.auto.commit=false", "isolation.level=read_committed"))
    spots = [TopicPartition(TOPIC, p) for p in range(6)]
    for s in spots:
        s.offset = consumer.get_watermark_offsets(s, 20)[1]
    consumer.assign(spots)
    producer, mark, found = Producer(site("a", "acks=all", "linger.ms=0")), f"delay{time.time_ns()}", []
    for i in range(int(count)):
        producer.produce(TOPIC, "-1", key=mark, partition=i % 6)
        producer.poll(0)
        for m in consumer.consume(100, 0.02):
            if not m.error() and m.key() == mark.encode():
                found.append(time.time() - m.timestamp()[1] / 1000)
    producer.flush(20)
    while len(found) < int(count):
        found += [time.time() - m.timestamp()[1] / 1000 for m in consumer.consume(100, 0.02) if not m.error() and m.key() == mark.encode()]
    found.sort()
    print(f"A に届いてから、B で読めるまで（{len(found):,} 件）：中央値 {statistics.median(found):.2f} 秒、99% {found[int(len(found) * .99)]:.2f} 秒、最大 {found[-1]:.2f} 秒")


def rescue():
    there = {m.value() for m in whole("b", TOPIC)}
    left = [m for m in whole("a", TOPIC) if m.value() not in there]
    producer = Producer(site("b", "acks=all", "enable.idempotence=true"))
    for m in left:
        producer.produce(TOPIC, m.value(), m.key(), partition=m.partition(), timestamp=m.timestamp()[1])
    print(f"B へ送り直した：{len(left):,} 件、届かなかった {producer.flush(20):,} 件")


def report(stage=""):
    sent = {k: lines(f"sent-{k}") for k in "ab"}
    seen = {k: lines(f"read-{k}") for k in "ab"}
    ids = {k: [n for n, _ in v if n >= 0] for k, v in {"sa": sent["a"], "sb": sent["b"], "ra": seen["a"], "rb": seen["b"]}.items()}
    every, handled = set(ids["sa"]) | set(ids["sb"]), Counter(ids["ra"] + ids["rb"])
    print(f"届いたと言われた番号：A {len(ids['sa']):,} 件、B {len(ids['sb']):,} 件")
    print(f"処理した番号：A {len(ids['ra']):,} 件、B {len(ids['rb']):,} 件")
    if stage != "back":
        there = {int(m.value()) for m in whole("b", TOPIC)}
        print(f"A に届いたのに、B に無い：{len(set(ids['sa']) - there):,} 件")
    print(f"一度も処理していない：{len(every - set(handled)):,} 件")
    print(f"二度処理した：{sum(1 for c in handled.values() if c > 1):,} 件")
    if stage != "back" and sent["b"]:
        last, first = max(t for _, t in sent["a"]), min(t for _, t in sent["b"])
        print(f"書けなかった時間：{first - last:.0f} 秒")


command, *args = sys.argv[1:]
if command in ("send", "read"):
    {"send": send, "read": read}[command](args[0], int(args[1]))
elif command == "clear":
    [f.unlink() for f in LOG.iterdir()]
else:
    {"delay": delay, "same": same, "report": report, "rescue": rescue}[command](*args)
