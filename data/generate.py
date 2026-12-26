#!/usr/bin/env python3
"""しおさいマーケットの演習データと、埋め込んだ正解（answers.json）を作る。Python の標準ライブラリだけで動く。

    python3 data/generate.py small            # data/out/small/ に作る（small・medium・large）
    python3 data/generate.py medium --jobs 4  # 並列の数を変えても、できるデータは同じ

乱数の種を日ごとに固定しているので、同じ版の Python なら誰が作っても同じ中身になる。
時刻はすべて日本時間で、時差の表記は付けない。登場する人・店・連絡先はすべて架空。
"""
import argparse
import csv
import hashlib
import io
import json
import multiprocessing
import os
import random
import time
from bisect import bisect_right
from collections import Counter
from datetime import date, datetime, timedelta
from itertools import accumulate
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261225
START, DAYS = date(2026, 9, 1), 91              # 2026-09-01 〜 2026-11-30
SALE_DAY = date(2026, 11, 27)                   # 大きな売出しの日（注文がふだんの約4倍）
BROKEN_DAY = date(2026, 10, 14)                 # 壊れたファイルを別に用意する日
DRIFT_DAY = date(2026, 11, 10)                  # 新しい出品の価格の分布が変わる日
#            注文、利用者、出品者、出品、注文1件あたりの「見ただけ」のイベント
SCALES = {"small": (20_000, 4_000, 400, 3_000, 5.8),
          "medium": (1_000_000, 100_000, 5_000, 60_000, 0.8),
          "large": (10_000_000, 500_000, 20_000, 300_000, 0.8)}
HOT_SHARE = (0.20, 0.08, 0.05)                  # 注文が集中する三つの店の割合
CANCEL, NO_PAYMENT, DUPLICATE, LATE, ABANDON = 0.06, 0.001, 0.005, 0.02, 0.6
HOURS = (3, 2, 1, 1, 1, 2, 4, 7, 8, 8, 9, 10, 14, 11, 9, 9, 10, 11, 13, 16, 20, 22, 17, 9)
DAY_MS = 86_400_000
CATEGORIES = {"食品": 1800, "衣類": 3600, "本": 1200, "家電": 24000, "雑貨": 1500,
              "ハンドメイド": 2800, "スポーツ": 5200, "おもちゃ": 2200}
PRICE_TENTHS = (4, 5, 6, 7, 8, 9, 10, 10, 11, 12, 14, 16, 20, 28, 45)  # 基準の価格に対する倍率（10分の1単位）
ITEMS = {"食品": ("干物の詰合せ", "みかんジャム", "海苔", "焼き菓子"), "衣類": ("麻のシャツ", "毛糸の帽子", "作業着", "浴衣"),
         "本": ("港町の写真集", "料理の本", "図鑑", "絵本"), "家電": ("卓上ランプ", "炊飯器", "小型スピーカー", "扇風機"),
         "雑貨": ("湯のみ", "手ぬぐい", "かご", "置き時計"), "ハンドメイド": ("革の小銭入れ", "貝のピアス", "刺しゅうの布", "木の皿"),
         "スポーツ": ("釣りざお", "水中めがね", "テント", "運動靴"), "おもちゃ": ("積み木", "たこ", "木の汽車", "パズル")}
ADJ = ("手作りの", "使いやすい", "軽い", "贈り物に向く", "丈夫な", "昔ながらの")
FAMILY = ("潮田", "浜野", "磯部", "岬", "波多", "渚", "灘", "港", "汐見", "入江", "沖", "海老原")
GIVEN = ("あおい", "はると", "みお", "そうた", "ゆい", "りく", "さくら", "けん", "なぎ", "ひなた", "れん", "まこと")
PREFS = ("北海道", "宮城県", "東京都", "神奈川県", "新潟県", "静岡県", "愛知県", "大阪府", "兵庫県", "広島県", "高知県", "福岡県")
METHODS = ("card", "card", "card", "bank", "store")
TABLES = ("users", "sellers", "listings", "orders", "payments", "order_events", "clicks")
W = {}                                          # 子プロセスと共有する、作り終えたマスター


def rng(*key):
    return random.Random("/".join(map(str, (SEED, *key))))


def stamp(day, ms):
    s, ms = divmod(ms, 1000)
    return f"{day} {s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}.{ms:03}"


def write(path, text):
    data = text.encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def table(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def masters(scale):
    """利用者・出品者・出品を作る。出品は出品した日の順に並べ、番号を付ける。"""
    n_orders, n_users, n_sellers, n_listings, _ = SCALES[scale]
    r = rng(scale, "users").random
    users = [(i, FAMILY[int(r() * 12)] + " " + GIVEN[int(r() * 12)], f"user{i}@example.com", f"000-{i // 10000:04}-{i % 10000:04}",
              PREFS[int(r() * 12)], 1950 + int(r() * 58), str(START - timedelta(days=1 + int(r() * 900)))) for i in range(1, n_users + 1)]
    r = rng(scale, "sellers").random
    sellers = [[i, f"{FAMILY[int(r() * 12)]}{('商店', '工房', '堂', '屋')[int(r() * 4)]} {i}", "shop" if r() < 0.4 else "individual",
                PREFS[int(r() * 12)], str(START - timedelta(days=1 + int(r() * 900)))] for i in range(1, n_sellers + 1)]
    hot = [1 + n_sellers * k // 10 for k in (3, 6, 8)]
    for h in hot:
        sellers[h - 1][2] = "shop"
    r = rng(scale, "listings").random
    names, bases = list(CATEGORIES), list(CATEGORIES.values())
    days = sorted(-1 - int(r() * 300) if r() < 0.6 else int(r() * DAYS) for _ in range(n_listings))
    drift = (DRIFT_DAY - START).days
    listings, weights = [], []
    for i, d in enumerate(days, 1):
        x = r()
        seller = hot[int(x * 50)] if x < 0.06 else 1 + int(r() * n_sellers)
        c, t, photos = int(r() * 8), int(r() * len(PRICE_TENTHS)), 1 + int(r() * 8)
        price = bases[c] * PRICE_TENTHS[t] // 10
        if d >= drift:
            price = price * 16 // 10
        price = price // 10 * 10
        item, adj = ITEMS[names[c]][int(r() * 4)], ADJ[int(r() * 6)]
        listings.append((i, seller, f"{adj}{item}", f"{adj}{item}です。写真は{photos}枚あります。{names[c]}をお探しの方へ。",
                         names[c], price, photos, str(START + timedelta(days=d))))
        weights.append((60 + 15 * photos) * (len(PRICE_TENTHS) + 3 - t))  # 写真が多く、割安なほど売れやすい
    groups = {}
    for i, l in enumerate(listings):
        groups.setdefault(hot.index(l[1]) if l[1] in hot else 3, []).append(i)
    picks = [(g, list(accumulate(weights[i] for i in g)), [days[i] for i in g]) for g in (groups[k] for k in range(4))]
    return users, sellers, listings, hot, picks


def orders_per_day(total):
    w = [(13 if (START + timedelta(days=d)).weekday() >= 5 else 10) * (4 if START + timedelta(days=d) == SALE_DAY else 1) for d in range(DAYS)]
    cum = [total * c // sum(w) for c in accumulate(w)]
    return [(b - a, a + 1) for a, b in zip([0] + cum, cum)]


def one_day(args):
    """1日分の注文・支払い・注文のイベント・クリックを書き、正解の材料を返す。"""
    scale, d, count, first_id = args
    users, listings, hot, picks, out = W["users"], W["listings"], W["hot"], W["picks"], W["out"]
    day, r = START + timedelta(days=d), rng(scale, "day", d).random
    hour_cum = list(accumulate(HOURS))
    bounds = []
    for g, cum, listed in picks:                # その日より前に出品されたものだけを選ぶ
        k = bisect_right(listed, d - 1)
        bounds.append((g, cum, k, cum[k - 1]))

    def moment():
        return bisect_right(hour_cum, r() * hour_cum[-1]) * 3_600_000 + int(r() * 3_600_000)

    def pick():
        x, group = r(), 3
        for k, share in enumerate(HOT_SHARE):
            if x < share:
                group = k
                break
            x -= share
        g, cum, k, top = bounds[group]
        return listings[g[bisect_right(cum, int(r() * top), 0, k)]]

    a = Counter()
    by_seller, sold, food, top_pref, top_cat = Counter(), Counter(), Counter(), Counter(), Counter()
    orders, payments, events, clicks = [], [], [], []
    purchases, carts = {}, []

    def click(kind, t, user, listing, device):
        clicks.append((t, kind, user, listing, device))

    for k, t in enumerate(sorted(moment() for _ in range(count))):
        oid, u, l = first_id + k, users[int(r() * len(users))], pick()
        qty = 1 if r() < 0.85 else 2 + int(r() * 3)
        item = l[5] * qty
        ship = 0 if item >= 10_000 else (500, 700, 900)[int(r() * 3)]
        tax, seller = item // 10, l[1]
        total, paid = item + ship + tax, min(t + 5_000 + int(r() * 600_000), DAY_MS - 1)
        cancelled = min(paid + 60_000 + int(r() * 21_600_000), DAY_MS - 1) if r() < CANCEL else None
        status = "cancelled" if cancelled is not None else "paid"
        orders.append((oid, u[0], l[0], seller, qty, item, ship, tax, total, status, stamp(day, t),
                       stamp(day, cancelled) if cancelled is not None else ""))
        a["orders"] += 1
        a["total_all"] += total
        by_seller[seller] += 1
        if cancelled is None:
            a["item"] += item
            a["shipping"] += ship
            a["tax"] += tax
            sold[seller] += 1
            if l[4] == "食品":
                food[seller] += 1
                if seller == hot[0]:
                    a["top_food_item"] += item
        else:
            a["cancelled_orders"] += 1
            a["cancelled_total"] += total
        if seller == hot[0]:
            top_pref[u[4]] += 1
            top_cat[l[4]] += 1
        if cancelled is None and r() < NO_PAYMENT:
            a["missing_payments"] += 1
        else:
            payments.append((oid, oid, total, METHODS[int(r() * 5)], "refunded" if cancelled is not None else "captured", stamp(day, paid)))
        base = {"order_id": oid, "user_id": u[0], "listing_id": l[0], "seller_id": seller, "quantity": qty,
                "item_amount": item, "shipping_fee": ship, "tax": tax, "total_amount": total}
        for n, (kind, at) in enumerate((("placed", t), ("paid", paid), ("cancelled", cancelled)), 1):
            if at is not None:
                events.append((at, f"o{oid}-{n}", {"type": kind, **base}))
        device = "app" if r() < 0.6 else "web"
        cart = max(0, t - 5_000 - int(r() * 300_000))
        click("view", max(0, cart - 5_000 - int(r() * 900_000)), u[0], l[0], device)
        click("cart", cart, u[0], l[0], device)
        click("purchase", t, u[0], l[0], device)
        purchases.setdefault((u[0], l[0]), []).append(t)
        carts.append((cart, u[0], l[0]))
    for _ in range(int(count * ABANDON)):       # かごに入れたまま買わない
        t, u, l, device = min(moment(), 82_800_000), users[int(r() * len(users))][0], pick()[0], "app" if r() < 0.6 else "web"
        click("view", max(0, t - 5_000 - int(r() * 900_000)), u, l, device)
        click("cart", t, u, l, device)
        carts.append((t, u, l))
    for _ in range(int(count * SCALES[scale][4])):  # 見ただけ。3割はログインしていない
        click("view", moment(), None if r() < 0.3 else users[int(r() * len(users))][0], pick()[0], "app" if r() < 0.6 else "web")
    a["carts"] = len(carts)
    a["abandoned_carts"] = sum(not any(t < p <= t + 1_800_000 for p in purchases.get((u, l), ())) for t, u, l in carts)

    def arrive(rows, name):
        """届いた順に並べる。一部は遅れて届き、一部は同じ event_id で二度届く。"""
        lines = []
        for at, eid, body in rows:
            delay = int(r() * 5_000)
            if at < 82_800_000 and r() < LATE:
                delay = 60_000 + int(r() * 2_640_000)
            got = min(at + delay, DAY_MS - 1)
            head = {"event_id": eid, **body, "event_time": stamp(day, at)}
            lines.append((got, eid, 0, head))
            a[name] += 1
            if got - at >= 60_000:
                m = (got - at) // 60_000
                a[f"{name}_late"] += 1
                a[f"{name}_late_{'1_5' if m < 5 else '5_15' if m < 15 else '15_45'}min"] += 1
                a[f"max_{name}"] = max(a[f"max_{name}"], got - at)
            if r() < DUPLICATE:
                a[f"{name}_duplicates"] += 1
                lines.append((min(got + 1_000 + int(r() * 600_000), DAY_MS - 1), eid, 1, head))
        lines.sort(key=lambda x: x[:3])
        return "".join(json.dumps({**h, "arrived_at": stamp(day, got)}, ensure_ascii=False, separators=(",", ":")) + "\n" for got, _, _, h in lines)

    clicks.sort(key=lambda c: (c[0], c[1], c[2] or 0, c[3]))
    rows = [(c[0], f"c{d:02}{i:08}", {"type": c[1], "user_id": c[2], "listing_id": c[3], "device": c[4]}) for i, c in enumerate(clicks, 1)]
    order_head = ("order_id", "user_id", "listing_id", "seller_id", "quantity", "item_amount", "shipping_fee", "tax",
                  "total_amount", "status", "ordered_at", "cancelled_at")
    digests = {"orders": write(out / f"orders/{day}.csv", table(order_head, orders)),
               "payments": write(out / f"payments/{day}.csv", table(("payment_id", "order_id", "amount", "method", "status", "paid_at"), payments)),
               "order_events": write(out / f"order_events/{day}.jsonl", arrive(events, "order_events")),
               "clicks": write(out / f"clicks/{day}.jsonl", arrive(rows, "clicks"))}
    if day == BROKEN_DAY:                       # 金額が負、出品者が空、行の重複。三つは重ならない
        b, bad = Counter(), []
        for i, o in enumerate(orders):
            kind = i % 100
            if kind == 7:
                b["negative_amount"] += 1
                o = o[:5] + (-o[5],) + o[6:]
            elif kind == 41:
                b["missing_seller"] += 1
                o = o[:3] + ("",) + o[4:]
            bad.append(o)
            if kind == 83:
                b["duplicated_rows"] += 1
                bad.append(o)
        digests["broken"] = write(out / f"broken/orders-{day}.csv", table(order_head, bad))
        a.update({f"broken_{k}": v for k, v in b.items()})
        a["broken_rows"], a["broken_good_rows"] = len(bad), len(orders)
    return d, a, digests, by_seller, sold, food, top_pref, top_cat


def downstream(source):
    """データセットの一覧から、source をもとに作られるものをすべてたどる。"""
    datasets, hit = json.loads((HERE / "datasets.json").read_text(encoding="utf-8")), {source}
    while True:
        more = {x["name"] for x in datasets if hit & set(x["inputs"])} - hit
        if not more:
            return [x["name"] for x in datasets if x["name"] in hit]
        hit |= more


def first(counter):
    return min(counter, key=lambda k: (-counter[k], k))


def main():
    ap = argparse.ArgumentParser(description="しおさいマーケットの演習データを作る")
    ap.add_argument("scale", choices=SCALES)
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1), help="並列の数（既定は最大 8）")
    ap.add_argument("--out", type=Path, help="出力先（既定は data/out/<規模>）")
    o = ap.parse_args()
    began, out = time.time(), o.out or HERE / "out" / o.scale
    users, sellers, listings, hot, picks = masters(o.scale)
    W.update(users=users, listings=listings, hot=hot, picks=picks, out=out)
    tasks = [(o.scale, d, c, f) for d, (c, f) in enumerate(orders_per_day(SCALES[o.scale][0]))]
    with multiprocessing.get_context("fork").Pool(o.jobs) as pool:
        results = sorted(pool.imap_unordered(one_day, sorted(tasks, key=lambda t: -t[2])), key=lambda x: x[0])
    a, by_seller, sold, food, top_pref, top_cat = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
    for _, one, _, *counters in results:
        for k, v in one.items():
            a[k] = max(a[k], v) if k.startswith("max_") else a[k] + v
        for whole, part in zip((by_seller, sold, food, top_pref, top_cat), counters):
            whole.update(part)
    digests = {t: hashlib.sha256("".join(x[2][t] for x in results).encode()).hexdigest() for t in TABLES[3:]}
    digests["broken"] = next(x[2]["broken"] for x in results if "broken" in x[2])
    digests["users"] = write(out / "users.csv", table(("user_id", "name", "email", "phone", "prefecture", "birth_year", "registered_on"), users))
    digests["sellers"] = write(out / "sellers.csv", table(("seller_id", "name", "kind", "prefecture", "registered_on", "sold_count"),
                                                         [(*s, sold[s[0]]) for s in sellers]))
    digests["listings"] = write(out / "listings.csv", table(("listing_id", "seller_id", "title", "description", "category", "price", "photos", "listed_on"), listings))
    prices = {k: [l[5] for l in listings if str(START) <= l[7] and (l[7] >= str(DRIFT_DAY)) == k] for k in (False, True)}
    pref = {s[0]: s[3] for s in sellers}
    top = hot[0]

    def events(name):
        late = {f"{k}min": a[f"{name}_late_{k}min"] for k in ("1_5", "5_15", "15_45")}
        return {"unique": a[name], "duplicates": a[f"{name}_duplicates"], "lines": a[name] + a[f"{name}_duplicates"],
                "late": {"at_least_1min": a[f"{name}_late"], **late, "max_ms": a[f"max_{name}"]}}

    answers = {
        "scale": o.scale, "period": [str(START), str(START + timedelta(days=DAYS - 1))],
        "rows": {"users": len(users), "sellers": len(sellers), "listings": len(listings), "orders": a["orders"],
                 "payments": a["orders"] - a["missing_payments"]},
        "sale_day": {"date": str(SALE_DAY), "orders": tasks[(SALE_DAY - START).days][2]},
        "hot_sellers": [{"seller_id": s, "orders": n, "share": round(n / a["orders"], 4)}
                        for s, n in sorted(by_seller.items(), key=lambda x: (-x[1], x[0]))[:3]],
        "order_events": events("order_events"), "clicks": events("clicks"),
        "carts": {"total": a["carts"], "abandoned_30min": a["abandoned_carts"]},
        "missing_payments": a["missing_payments"],
        "gmv": {"all_total": a["total_all"], "without_cancelled": a["total_all"] - a["cancelled_total"], "items_only": a["item"],
                "difference": {"cancelled": a["cancelled_total"], "shipping": a["shipping"], "tax": a["tax"]}},
        "broken_day": {"date": str(BROKEN_DAY), "rows": a["broken_rows"], "correct_rows": a["broken_good_rows"],
                       **{k: a[f"broken_{k}"] for k in ("negative_amount", "missing_seller", "duplicated_rows")},
                       "affected_datasets": downstream("orders")},
        "duplicate_datasets": [["daily_sales", "keiri_sales_by_day"], ["seller_daily_sales", "shop_revenue"]],
        "derivable_datasets": {"seller_monthly_sales": "seller_daily_sales", "daily_item_sales": "seller_daily_sales"},
        "drift": {"date": str(DRIFT_DAY), "column": "listings.price",
                  "mean_before": sum(prices[False]) // len(prices[False]), "mean_after": sum(prices[True]) // len(prices[True])},
        "questions": [
            {"needs": "document", "question": "食品を出品するとき、発送の日に賞味期限は何日以上残っている必要がありますか。", "answer": "30日", "policies": ["P02"]},
            {"needs": "document", "question": "返品は、届いた日から何日以内まで受け付けますか。", "answer": "14日", "policies": ["P06"]},
            {"needs": "document", "question": "出品者は、支払いの確認から何営業日以内に発送しますか。", "answer": "3営業日", "policies": ["P08"]},
            {"needs": "graph", "question": f"出品者 {top} と同じ都道府県にいる出品者は、ほかに何人いますか。",
             "answer": sum(p == pref[top] for p in pref.values()) - 1},
            {"needs": "graph", "question": f"出品者 {top} への注文がいちばん多いのは、どの都道府県の利用者ですか。", "answer": first(top_pref)},
            {"needs": "graph", "question": f"出品者 {top} の出品で、注文がいちばん多いカテゴリーは何ですか。", "answer": first(top_cat)},
            {"needs": "both", "question": f"出品者 {top} の食品の注文にかかる販売手数料は、合計でいくらですか（1円未満は切り捨て）。",
             "answer": a["top_food_item"] * 8 // 100, "policies": ["P03"]},
            {"needs": "both", "question": "本人確認が要る価格の商品を出品している出品者は、何人いますか。",
             "answer": len({l[1] for l in listings if l[5] >= 50_000}), "policies": ["P07"]},
            {"needs": "both", "question": "返品を原則として受け付けないカテゴリーで、取り消されていない注文がいちばん多い出品者は、どの番号ですか。",
             "answer": first(food), "policies": ["P06"]}],
        "sha256": {t: digests[t] for t in (*TABLES, "broken")}}
    for name in ("policies.json", "datasets.json"):
        write(out / name, (HERE / name).read_text(encoding="utf-8"))
    write(out / "answers.json", json.dumps(answers, ensure_ascii=False, indent=2) + "\n")
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"{o.scale}：注文 {a['orders']:,} 件、クリック {answers['clicks']['lines']:,} 行、合計 {size / 1e6:,.1f}MB、{time.time() - began:.1f} 秒")
    print(f"出力先：{out}")


if __name__ == "__main__":
    main()
