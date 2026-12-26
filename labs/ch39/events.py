"""第39章：orders-events を、いまの終わりまで読み、1 件を 1 行の JSON で書き出す（クラスターの中で動く）

    labs/kafka/run.sh labs/ch39/events.py
"""
import json

from confluent_kafka import Consumer, KafkaError
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroDeserializer
from confluent_kafka.serialization import MessageField, SerializationContext

from conn import connect

TOPIC = "orders-events"
decode, where = AvroDeserializer(SchemaRegistryClient({"url": "http://registry:8081"})), SerializationContext(TOPIC, MessageField.VALUE)
# どこまで読んだかは残さない。何度でも、始めから読む
consumer = Consumer(connect("orders-reader", "group.id=orders-metrics", "auto.offset.reset=earliest",
                            "enable.auto.commit=false", "enable.partition.eof=true"))
consumer.subscribe([TOPIC])
ended = set()
while not consumer.assignment() or len(ended) < len(consumer.assignment()):
    message = consumer.poll(30)
    if message is None:
        raise SystemExit("30 秒待っても、何も届きません")
    if message.error():
        if message.error().code() != KafkaError._PARTITION_EOF:
            raise SystemExit(f"読めません：{message.error().name()}")
        ended.add(message.partition())
        continue
    print(json.dumps(decode(message.value(), where), default=str))
consumer.close()
