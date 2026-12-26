"""標準入力の JSON を 1 行ずつ、トピックへ送る

    send.py <利用者> <トピック> <キーにする列> [-c 名前=値]… [--no-empty-key]

--no-empty-key を付けると、キーにする列が空の行は、キーなしで送る（付けないと「None」というキーになる）。

終わったら、届いたと確かめられた件数と、パーティションごとの件数を表示する。
"""
import argparse
import collections
import json
import sys
import time

from confluent_kafka import KafkaException, Producer

from conn import connect

parser = argparse.ArgumentParser()
parser.add_argument("user")
parser.add_argument("topic")
parser.add_argument("key")
parser.add_argument("-c", action="append", default=[])
parser.add_argument("--no-empty-key", action="store_true")
a = parser.parse_args()
sent, failed = collections.Counter(), collections.Counter()


def report(error, message):
    if error:
        failed[error.name()] += 1
    else:
        sent[message.partition()] += 1


producer = Producer(connect(a.user, "acks=all", "enable.idempotence=true", "linger.ms=20", *a.c))
began, lines = time.time(), 0
for line in sys.stdin:
    line = line.strip()
    key = json.loads(line)[a.key]
    key = None if key is None and a.no_empty_key else str(key)
    while True:
        try:
            producer.produce(a.topic, value=line, key=key, on_delivery=report)
            break
        except BufferError:          # 送るのが追いつかない。少し待つ
            producer.poll(0.1)
    producer.poll(0)
    lines += 1
try:
    producer.flush(60)
except (KafkaException, SystemError) as e:      # 送る係そのものが、断られたとき
    failed[(e.__cause__ or e).args[0].name()] += lines
seconds = time.time() - began
print(f"送った {lines:,} 件、届いた {sum(sent.values()):,} 件、失敗 {sum(failed.values()):,} 件（{seconds:.1f} 秒）")
if sent:
    print("パーティションごと：" + "、".join(f"{p}={n:,}" for p, n in sorted(sent.items())))
for name, n in failed.items():
    print(f"失敗の理由：{name} {n:,} 件")
sys.exit(1 if failed or lines != sum(sent.values()) else 0)
