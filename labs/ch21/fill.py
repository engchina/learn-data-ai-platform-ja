"""第21章：小さいクラスターへ 10 KB ずつ送り、書けた件数を数える

    fill.py send <件数> [--new] [--rate 1 秒の件数]     失敗するまで送る。--new は、記録を初めからにする
    fill.py count                   残っている件数を、送った記録と比べる
"""
import os
import sys
import time
from collections import Counter
from pathlib import Path

from confluent_kafka import Consumer, Producer, TopicPartition

from conn import connect

SMALL = ["bootstrap.servers=shiosai-small-kafka-bootstrap:9092", "security.protocol=PLAINTEXT"]
memo, topic = Path("/tmp/fill"), "big"
pause = 1 / int(sys.argv[sys.argv.index("--rate") + 1]) if "--rate" in sys.argv else 0.002
if "--new" in sys.argv:
    memo.unlink(missing_ok=True)
if sys.argv[1] == "send":
    count, done, failed = int(sys.argv[2]), 0, Counter()
    producer = Producer(connect("admin", *SMALL, "acks=all", "enable.idempotence=true", "message.timeout.ms=20000"))

    def report(error, message):
        global done
        if error:
            failed[error.name()] += 1
        else:
            done += 1
            memo.open("ab").write(message.key() + b"\n")

    began = time.time()
    for i in range(count):
        producer.produce(topic, os.urandom(10_000), f"{time.time_ns()}", on_delivery=report)
        producer.poll(pause)
        if failed:
            break
    producer.flush(30)
    print(f"書けた {done:,} 件（約 {done / 100:,.0f} MB）、失敗 {dict(failed) or 'なし'}、{time.time() - began:.0f} 秒")
else:
    consumer = Consumer(connect("admin", *SMALL, "group.id=count", "enable.partition.eof=true"))
    consumer.assign([TopicPartition(topic, 0, 0)])
    wrote, found = set(memo.read_bytes().split()), set()
    while (message := consumer.poll(30)) is not None and not message.error():
        found.add(message.key())
    print(f"書けたと言われた {len(wrote):,} 件、残っている {len(found):,} 件、欠けた {len(wrote - found):,} 件")
