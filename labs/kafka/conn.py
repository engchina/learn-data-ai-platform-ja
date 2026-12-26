"""Kafka へつなぐ設定。パスワードは、Secret から読む"""
import logging
from pathlib import Path

QUIET = logging.getLogger("rdkafka")       # ライブラリの記録は表示しない。結果は、プログラムが自分で書く
QUIET.addHandler(logging.NullHandler())
QUIET.propagate = False


def connect(user, *settings):
    """利用者の名前から、confluent-kafka の設定を作る。settings は「名前=値」で足す"""
    return {
        "bootstrap.servers": "shiosai-kafka-kafka-bootstrap:9092",
        "security.protocol": "SASL_PLAINTEXT", "sasl.mechanism": "SCRAM-SHA-512",
        "sasl.username": user, "sasl.password": Path(f"/users/{user}/password").read_text(),
        "logger": QUIET, **dict(s.split("=", 1) for s in settings),
    }
