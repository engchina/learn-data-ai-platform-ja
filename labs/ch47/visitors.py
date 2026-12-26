"""第47章：演習用の訪問者。本物の利用者はいないので、買うかどうかは、演習データを作った式で決める

    訪問ごとに、候補の 100 件をサーバーに渡し、選ばれた一品を見せる。買う確率は、
        0.005 × その出品の売れやすさ（平均 1） × その人の買いやすさ（平均 1）
    売れやすさは data/generate.py が注文を作ったときの重み。サーバーも集計も、この値は知らない
"""
import sys
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

import ranker_client as rc

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "data"))
import generate as g  # noqa: E402

AS_OF, CANDIDATES, BATCH = date(2026, 11, 17), 100, 100
HERE = Path.home() / "shiosai-ml"


def shelf():
    """その日に並んでいた出品の番号と、売れやすさ"""
    users, *_, picks = g.masters("medium")
    weight, day = np.zeros(g.SCALES["medium"][3] + 1), (AS_OF - g.START).days
    for (ids, cumulative, listed), share in zip(picks, (*g.HOT_SHARE, 1 - sum(g.HOT_SHARE))):
        k = bisect_right(listed, day - 1)
        weight[np.array(ids[:k]) + 1] = share * np.diff(cumulative, prepend=0)[:k] / cumulative[k - 1]
    ids = pq.read_table(HERE / "features/training.parquet", columns=["listing_id"], filters=[("as_of", "=", AS_OF)])["listing_id"].to_numpy()
    return len(users), ids, weight / weight[ids].mean()


def visit(count, seed, days=14):
    """count 回の訪問を送り、訪問ごとの記録（利用者、日、版、買ったか）を返す"""
    n_users, ids, appeal = shelf()
    r = np.random.default_rng(seed)
    often = r.gamma(0.5, 1.0, n_users)                       # よく来る人と、めったに来ない人
    ready = r.gamma(1.0, 1.0, n_users)                       # 買いやすい人と、見るだけの人
    who = r.choice(n_users, count, p=often / often.sum())
    day = np.sort(r.integers(0, days, count))
    shown, luck = ids[r.integers(0, len(ids), (count, CANDIDATES))], r.random(count)

    def send(job):
        start, call = job
        part = slice(start, start + BATCH)
        got = call("/pick", {"users": (who[part] + 1).tolist(), "listings": shown[part].tolist()})
        version = np.array(got["versions"])
        bought = luck[part] < 0.005 * appeal[got["listings"]] * ready[who[part]]
        call("/outcomes", {"bought": {v: int(bought[version == v].sum()) for v in set(got["versions"])}})
        return version, bought

    with rc.connect() as calls, ThreadPoolExecutor(2 * len(calls)) as pool:
        starts = range(0, count, BATCH)
        done = list(pool.map(send, ((s, calls[i % len(calls)]) for i, s in enumerate(starts))))
    return {"user_id": who + 1, "day": day, "version": np.concatenate([d[0] for d in done]), "bought": np.concatenate([d[1] for d in done])}


if __name__ == "__main__":
    import time

    import pyarrow as pa
    name, count, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    started = time.perf_counter()
    rows = visit(count, seed)
    (HERE / "experiment").mkdir(exist_ok=True)
    pq.write_table(pa.table(rows), HERE / f"experiment/{name}.parquet")
    print(f"{count:,} 回の訪問、{len(np.unique(rows['user_id'])):,} 人。{time.perf_counter() - started:.0f} 秒")
