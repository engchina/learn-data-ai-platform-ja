"""呼び出しの受け口（第50章）。Alertmanager から届いた知らせを、1 行ずつ残す"""
import json
import threading
from datetime import datetime

from fastapi import FastAPI, Request

app, lock = FastAPI(), threading.Lock()


@app.post("/{kind}")
async def receive(kind: str, request: Request):
    body = await request.json()
    with lock, open("/tmp/pages.jsonl", "a") as out:
        for a in body["alerts"]:
            out.write(json.dumps({"at": datetime.now().strftime("%H:%M:%S"), "kind": kind, "status": a["status"],
                                  "name": a["labels"]["alertname"], **a["annotations"]}, ensure_ascii=False) + "\n")
    return "ok"


@app.get("/healthz")
def healthz():
    return "ok"
