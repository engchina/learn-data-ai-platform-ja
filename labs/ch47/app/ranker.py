"""第47章：候補の中から、いちばん売れそうな一品を選ぶサーバー。CPU で動く

    POST /pick      訪問ごとの利用者と候補を受け取り、選んだ出品、使った版、予測の確率を返す
    POST /outcomes  買ったかどうかの数を受け取る
    GET  /rollout   いまの割り当ての設定
    GET  /metrics   Prometheus が集める値
"""
import json
import os
import threading
import time
from datetime import date

import mlflow
import numpy as np
import pyarrow.parquet as pq
import torch
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Histogram,
                               generate_latest)
from pydantic import BaseModel

import features as f
import split
import store

CONFIG = "/config/rollout.json"
AS_OF = date.fromisoformat(os.environ.get("AS_OF", "2026-11-17"))
VISITS = Counter("ranker_visits", "選んだ回数", ["version"])
ERRORS = Counter("ranker_errors", "選べなかった回数", ["version"])
SCORES = Counter("ranker_score_sum", "選んだ出品の、予測の確率の合計", ["version"])
BOUGHT = Counter("ranker_bought", "買われた回数", ["version"])
SECONDS = Histogram("ranker_seconds", "まとめて選ぶのにかかった秒", ["version"],
                    buckets=[.001, .002, .005, .01, .02, .05, .1, .2, .5, 1])


def table():
    """その日の朝の特徴量。本物では、特徴量を番号で引く置き場所から読む"""
    t = pq.read_table(f"{store.FOLDER}/training.parquet", filesystem=store.files(), filters=[("as_of", "=", AS_OF)])
    rows = {c: t[c].to_numpy() for c in ("listing_id", *f.FEATURES)}
    place = np.full(rows["listing_id"].max() + 1, -1)
    place[rows["listing_id"]] = np.arange(len(t))
    return place, torch.from_numpy(f.inputs(rows))


PLACE, INPUTS = table()
models, state, lock = {}, {"stamp": None}, threading.Lock()


def model(version):
    if version not in models:
        models[version] = mlflow.pytorch.load_model(f"models:/sold-next-7d/{version}")
    return models[version]


def rollout():
    """割り当ての設定。ファイルが変わったら、読み直す"""
    stamp = os.stat(CONFIG).st_mtime_ns
    if stamp != state["stamp"]:
        with lock, open(CONFIG) as file:
            config = json.load(file)
            for version in (config["champion"], config["challenger"]):
                if version:
                    model(version)                 # 使う前に、読んでおく
            state.update(stamp=stamp, config=config)
    return state["config"]


def choose(version, rows, zero=()):
    """rows は、訪問ごとの候補の場所。いちばん確率の高い候補の位置と、その確率を返す"""
    x = INPUTS[torch.from_numpy(rows)]
    for name in zero:                              # 取れなかった特徴量を、0 で埋める
        x[..., f.NUMBERS.index(name)] = 0.0
    with torch.no_grad():
        p = model(version)(x.reshape(-1, x.shape[-1])).reshape(rows.shape)
    best = p.max(dim=1)
    return best.indices.numpy(), best.values.numpy()


class Visits(BaseModel):
    users: list[int]
    listings: list[list[int]]


class Outcomes(BaseModel):
    bought: dict[str, int]


app = FastAPI(title="売れやすい一品")
rollout()


@app.post("/pick")
def pick(visits: Visits):
    config = rollout()
    ids = np.asarray(visits.listings)
    rows = PLACE[ids]
    if (rows < 0).any():
        raise HTTPException(422, "特徴量のない出品があります")
    new = np.array([bool(config["challenger"]) and split.is_new(config["salt"], u, config["percent"]) for u in visits.users])
    chosen, score = np.zeros(len(ids), int), np.zeros(len(ids))
    versions = np.where(new, config["challenger"] or "", config["champion"])
    for version, mine, zero in ((config["champion"], ~new, ()), (config["challenger"], new, config.get("zero", ()))):
        if not mine.any():
            continue
        started = time.perf_counter()
        try:
            chosen[mine], score[mine] = choose(version, rows[mine], zero)
        except Exception:
            ERRORS.labels(version).inc(int(mine.sum()))
            raise
        SECONDS.labels(version).observe(time.perf_counter() - started)
        VISITS.labels(version).inc(int(mine.sum()))
        SCORES.labels(version).inc(float(score[mine].sum()))
    return {"listings": ids[np.arange(len(ids)), chosen].tolist(), "versions": versions.tolist(), "scores": score.round(4).tolist()}


@app.post("/outcomes")
def outcomes(sent: Outcomes):
    for version, n in sent.bought.items():
        BOUGHT.labels(version).inc(n)
    return {"ok": True}


@app.get("/rollout")
def current():
    return rollout()


@app.get("/groups")
def groups(first: int, last: int):
    """利用者の番号の範囲の、割り当て。新しい版なら 1"""
    c = rollout()
    return "".join(str(int(split.is_new(c["salt"], u, c["percent"]))) for u in range(first, last + 1))


@app.get("/drift")
def drift():
    """入力の変化の記録（Step 3）"""
    with store.files().open_input_stream(f"{store.BUCKET}/monitor/drift.json") as s:
        return json.loads(s.read())


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
