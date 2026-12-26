"""流通総額の画面を、別の道で確かめる（第50章）。受け付けた注文を自分で足し、画面の数字と比べる"""
import json
import logging
import threading
import time
import urllib.request
from collections import deque
from contextlib import asynccontextmanager

from confluent_kafka import Consumer
from fastapi import FastAPI
from opentelemetry import metrics

import kafka

log = logging.getLogger("audit")
meter = metrics.get_meter("audit")
checks = meter.create_counter("shiosai.gmv.checks", description="照合の回数。result は ok か ng")
drift = meter.create_gauge("shiosai.gmv.drift", unit="{JPY}", description="画面の金額 − 受け付けた金額")
WAIT, EVERY = 30, 5             # 画面に出るのを待つ秒数、照合の間隔
seen = deque([(0.0, 0)])        # （いつ、そこまでの合計）
ids = set()                     # 足した注文の番号。客が送り直した注文を、二度足さない（第55章）
start = {"at": float("inf")}   # 先頭から足し始めた時刻。担当になるまでは、比べない


def number(value):
    """「1,200」のような書き方でも、金額として読む"""
    return int(str(value).replace(",", ""))


def again(consumer, parts):
    """担当になるたびに、先頭から足し直す。前の合計を残したままだと、二重に数える"""
    seen.append((0.0, 0))
    ids.clear()
    start["at"] = time.time()
    consumer.assign([type(p)(p.topic, p.partition, 0) for p in parts])


def add():
    consumer = Consumer(kafka.connect("gmv-audit", **{"group.id": "gmv-audit", "auto.offset.reset": "earliest",
                                                      "enable.auto.commit": False}))
    consumer.subscribe(["orders-live"], on_assign=again)
    while True:
        message = consumer.poll(1)
        if message and not message.error():
            order = json.loads(message.value())
            if order["order_id"] not in ids:
                ids.add(order["order_id"])
                seen.append((time.time(), seen[-1][1] + number(order["amount"])))


def compare():
    while True:
        time.sleep(EVERY)
        if time.time() - start["at"] < WAIT:
            continue                    # 足し直している間は、比べない
        try:
            shown = json.load(urllib.request.urlopen("http://gmv-view:8000/gmv", timeout=3))["gmv"]
        except OSError:
            continue                    # 画面に届かないのは、新しさの側で分かる
        while len(seen) > 1 and seen[1][0] < time.time() - WAIT:
            seen.popleft()
        low, high = seen[0][1], seen[-1][1]          # 30 秒前までの合計と、いまの合計
        gap = shown - low if shown < low else max(0, shown - high)
        checks.add(1, {"result": "ng" if gap else "ok"})
        drift.set(gap)
        if gap:
            log.warning("画面 %d 円、受け付けた注文 %d〜%d 円：%+d 円", shown, low, high, gap)


@asynccontextmanager
async def life(app):
    for work in (add, compare):
        threading.Thread(target=work, daemon=True).start()
    yield


app = FastAPI(lifespan=life)


@app.get("/healthz")
def healthz():
    return "ok"
