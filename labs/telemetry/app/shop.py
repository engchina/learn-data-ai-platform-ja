"""注文の受付（第49章）。注文を、トピック orders-live に流す"""
import asyncio
import json
import logging
import os
import threading
import time

from confluent_kafka import Producer
from fastapi import FastAPI, Header, HTTPException
from opentelemetry import metrics, trace
from opentelemetry.propagate import inject
from pydantic import BaseModel

import kafka

log = logging.getLogger("shop")
tracer = trace.get_tracer("shop")
orders = metrics.get_meter("shop").create_counter("shiosai.orders", description="受け付けた注文の数")
LABELS = os.environ.get("ORDER_LABELS", "category").split(",")   # 指標に付ける種類

app = FastAPI()
# 返事をしないブローカーは 3 秒で見切り、注文は 10 秒で諦める（既定は 60 秒と 300 秒。第55章）
producer = Producer(kafka.connect("shop", **{"enable.idempotence": True, "socket.timeout.ms": 3000,
                                             "message.timeout.ms": 10000}))


def poll():                              # 届いた知らせを、まとめて受け取る係。注文ごとに待つと、受付の手が足りなくなる
    while True:
        producer.poll(0.1)


threading.Thread(target=poll, daemon=True).start()


class Order(BaseModel):
    order_id: int
    user_id: int
    seller_id: int
    category: str
    amount: int


@app.post("/orders", status_code=202)
async def accept(order: Order, x_give_up_at: float | None = Header(None)):
    if x_give_up_at and time.time() > x_give_up_at:      # 客が諦めた後の注文は、流さない（第55章）
        raise HTTPException(504, "客が、もう待っていない")
    body = order.model_dump() | {"ordered_at": time.time()}
    with tracer.start_as_current_span("orders-live publish", kind=trace.SpanKind.PRODUCER,
                                      attributes={"messaging.destination.name": "orders-live",
                                                  "shiosai.order_id": order.order_id}):
        headers = {}
        inject(headers)                      # いまのトレースの番号を、traceparent に書く
        loop = asyncio.get_running_loop()
        done = loop.create_future()          # この注文が届けば None、だめなら理由が入る
        producer.produce("orders-live", key=str(order.order_id), value=json.dumps(body),
                         headers=list(headers.items()), on_delivery=lambda e, m: loop.call_soon_threadsafe(done.set_result, e))
        error = await done                   # 待つのは、この注文だけ。10 秒で、必ず結果が来る
        if error:
            raise HTTPException(503, f"届いたと確かめられない：{error}")
    orders.add(1, {k: str(getattr(order, k)) for k in LABELS})
    log.info("注文 %d を受け付けました（%d 円）", order.order_id, order.amount)
    return {"order_id": order.order_id}


@app.get("/healthz")
async def healthz():
    return "ok"
