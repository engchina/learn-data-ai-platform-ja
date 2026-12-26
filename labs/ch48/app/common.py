"""埋め込みのモデル、データベース、Kafka へのつなぎ方。三つのサービスで使う"""
import os
from pathlib import Path

import psycopg


def secret(name, key):
    return Path(f"/secrets/{name}/{key}").read_text()


def database(user, **settings):
    return dict(host="rag-db", dbname="postgres", user=user, password=secret("rag-db", user), **settings)


def connect(user):
    return psycopg.connect(**database(user), autocommit=True)


def kafka(user, **settings):
    return {"bootstrap.servers": "shiosai-kafka-kafka-bootstrap.kafka:9092",
            "security.protocol": "SASL_PLAINTEXT", "sasl.mechanism": "SCRAM-SHA-512",
            "enable.metrics.push": "false", "sasl.username": user, "sasl.password": secret(user, "password"),
            **{k.replace("_", "."): v for k, v in settings.items()}}


class Embedder:
    """文を 256 個の数にする。探す側と探される側で、頭に付ける言葉が違う（モデルの決まり）"""

    def __init__(self):
        import torch
        from sentence_transformers import SentenceTransformer
        from transformers.utils.logging import disable_progress_bar
        disable_progress_bar()
        torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "1")))
        self.model = SentenceTransformer("/model", device="cpu")

    def _run(self, head, texts):
        if not texts:
            return []
        vectors = self.model.encode([head + t for t in texts], batch_size=16,
                                    normalize_embeddings=True, show_progress_bar=False)
        return ["[" + ",".join(f"{x:.6f}" for x in v) + "]" for v in vectors]

    def documents(self, texts):
        return self._run("検索文書: ", texts)

    def query(self, text):
        return self._run("検索クエリ: ", [text])[0]
