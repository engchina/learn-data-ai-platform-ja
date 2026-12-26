"""第20章：イベントを読み、金額だけにして、別のトピックへ書く

    transfer.py <plain|transaction> <書く先> [--die 件数]

--die を付けると、その件数を書いた所で、「どこまで読んだか」を残す前に落ちる。
"""
import argparse
import json
import os

from confluent_kafka import Consumer, KafkaError, Producer

from conn import connect

parser = argparse.ArgumentParser()
parser.add_argument("mode", choices=["plain", "transaction"])
parser.add_argument("target")
parser.add_argument("--die", type=int, default=0)
a = parser.parse_args()
together = a.mode == "transaction"
SOURCE, BATCH = "trial-orders", 2000

consumer = Consumer(connect("admin", f"group.id={a.target}", "auto.offset.reset=earliest", "enable.auto.commit=false",
                            "enable.partition.eof=true", "isolation.level=read_committed", "session.timeout.ms=10000"))
producer = Producer(connect("admin", "enable.idempotence=true", *([f"transactional.id={a.target}"] if together else [])))
consumer.subscribe([SOURCE])
if together:
    producer.init_transactions()             # 前の自分が残した、途中のものを取り消す


def finish():
    """書いたものと、どこまで読んだかを確定する"""
    if together:                             # 二つを、一つのまとまりで確定する
        read = consumer.position(consumer.assignment())
        producer.send_offsets_to_transaction(read, consumer.consumer_group_metadata())
        producer.commit_transaction()
    else:                                    # 書いてから、別に残す
        consumer.commit(asynchronous=False)


written, ended = 0, set()
while not consumer.assignment() or len(ended) < len(consumer.assignment()):
    message = consumer.poll(1)
    if message is None:                      # 落ちた前の自分が、グループから外れるのを待つ
        continue
    if message.error():
        assert message.error().code() == KafkaError._PARTITION_EOF, message.error()
        ended.add(message.partition())
        continue
    if together and written % BATCH == 0:
        producer.begin_transaction()
    event = json.loads(message.value())
    producer.produce(a.target, json.dumps({"event_id": event["event_id"], "amount": event["total_amount"]}))
    producer.poll(0)
    written += 1
    if written == a.die:
        producer.flush()                     # ブローカーには、もう書かれている
        print(f"{written:,} 件を書いて、落ちました", flush=True)
        os._exit(1)
    if written % BATCH == 0:
        finish()
if written % BATCH:
    finish()
print(f"{written:,} 件を書いて、終わりました")
consumer.close()
