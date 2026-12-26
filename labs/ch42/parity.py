"""学習で使った値と、配信のときに 1 件ずつ計算した値を照らす"""
import random
import time

import numpy as np

import features as f
from compare import fit, load

DAY, COUNT = "2026-11-17", 500


def own(con, listing_id, as_of):
    """配信の担当が、説明だけを読んで別に書いた計算（わざと食い違いを入れてある）"""
    def ask(sql, *args):
        return con.execute(sql, args).fetchone()
    seller, category, price, photos, days = ask(
        "SELECT seller_id, category, price, photos, ?::DATE - listed_on FROM listings WHERE listing_id = ?", as_of, listing_id)
    average = ask("SELECT avg(price) FROM listings WHERE category = ?", category)[0]
    sold = "SELECT count(*) FROM orders WHERE {} = ? AND ordered_at >= ?::DATE - {}"
    return {"category": category, "price": price, "price_ratio": price / average, "photos": photos, "listed_days": days,
            "listing_sold_7d": ask(sold.format("listing_id", 7), listing_id, as_of)[0],
            "listing_sold_28d": ask(sold.format("listing_id", 28), listing_id, as_of)[0],
            "seller_sold_28d": ask(sold.format("seller_id", 28), seller, as_of)[0],
            "seller_listings": ask("SELECT count(*) FROM listings WHERE seller_id = ?", seller)[0]}


def main():
    test = load("training", "test")
    today = np.flatnonzero(test["as_of"].astype("datetime64[D]") == np.datetime64(DAY))
    picked = sorted(random.Random(42).sample(list(today), COUNT))
    learned = {k: test[k][picked] for k in f.FEATURES}
    con = f.history(until=DAY)                       # その日の 0 時までの注文と出品だけを入れる
    model = fit(load("training", "train"))
    print(f"{DAY} の出品 {COUNT} 件。注文は {con.execute('SELECT max(ordered_at)::VARCHAR FROM orders').fetchone()[0]} まで")
    served, spent = {}, {}
    for name, compute in (("own", own), ("one", f.one)):
        rows, spent[name] = [], []
        for i in picked:
            began = time.perf_counter()
            rows.append(compute(con, int(test["listing_id"][i]), DAY))
            spent[name].append((time.perf_counter() - began) * 1000)
        served[name] = {k: np.array([r[k] for r in rows]) for k in f.FEATURES}
    print("値が違う件数        別に書いた計算  同じ定義")
    for k in f.FEATURES:
        print(f"{k:18}  {(served['own'][k] != learned[k]).sum():>14}  {(served['one'][k] != learned[k]).sum():>8}")
    p = {k: model.predict_proba(f.inputs(v))[:, 1] for k, v in (("learned", learned), *served.items())}
    gap = {k: np.abs(p[k] - p["learned"]) for k in served}
    print(f"{'予測の差の平均':11}  {gap['own'].mean():>14.4f}  {gap['one'].mean():>8.4f}")
    print(f"{'予測の差の最大':11}  {gap['own'].max():>14.4f}  {gap['one'].max():>8.4f}")
    print(f"1 件の計算の時間（中央の値）：同じ定義 {np.median(spent['one']):.0f} ミリ秒")
    return 1 if any((served["one"][k] != learned[k]).any() for k in f.FEATURES) else 0


if __name__ == "__main__":
    raise SystemExit(main())
