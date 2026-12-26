"""直近の流通総額を見せる側（第49章）。トピック gmv-live を読み、指標として出す"""
import json
import logging
import threading
import time
from contextlib import asynccontextmanager

from confluent_kafka import Consumer
from fastapi import FastAPI
from opentelemetry import metrics, trace
from opentelemetry.propagate import extract

import kafka

log = logging.getLogger("view")
tracer = trace.get_tracer("view")
meter = metrics.get_meter("view")
gmv = meter.create_gauge("shiosai.gmv.live", unit="{JPY}", description="直近の流通総額")
delay = meter.create_histogram(
    "shiosai.order.visible", unit="s", description="注文から、流通総額に入るまでの時間",
    explicit_bucket_boundaries_advisory=[0.1, 0.25, 0.5, 1, 2.5, 5, 10, 15, 30, 60, 120])
now = {"gmv": 0, "orders": 0}


def follow():
    consumer = Consumer(kafka.connect("gmv-view", **{
        "group.id": "gmv-view", "auto.offset.reset": "earliest", "isolation.level": "read_committed"}))
    consumer.subscribe(["gmv-live"])
    while True:
        message = consumer.poll(1)
        if message is None or message.error():
            continue
        headers = {k: v.decode() for k, v in message.headers() or [] if v}
        # 届いたヘッダーのトレースの、続きとして記録する
        with tracer.start_as_current_span("gmv-live process", context=extract(headers), kind=trace.SpanKind.CONSUMER):
            row = json.loads(message.value())
            now.update(gmv=row["gmv"], orders=row["orders"])
            gmv.set(row["gmv"])
            seconds = time.time() - row["ordered_at"]
            delay.record(seconds)
            log.info("注文 %d まで入れました（%.1f 秒）", row["order_id"], seconds)


@asynccontextmanager
async def life(app):
    threading.Thread(target=follow, daemon=True).start()
    yield


app = FastAPI(lifespan=life)


@app.get("/gmv")
def latest():
    return now


@app.get("/healthz")
def healthz():
    return "ok"
