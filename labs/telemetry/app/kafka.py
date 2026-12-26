"""Kafka へつなぐ設定。パスワードは、Secret を置いたファイルから読む"""
from pathlib import Path


def connect(user, **more):
    return {
        "bootstrap.servers": "shiosai-kafka-kafka-bootstrap.kafka:9092",
        "security.protocol": "SASL_PLAINTEXT", "sasl.mechanism": "SCRAM-SHA-512",
        "sasl.username": user, "sasl.password": Path(f"/users/{user}/password").read_text(), **more}
