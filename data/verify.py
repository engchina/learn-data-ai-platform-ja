#!/usr/bin/env python3
"""演習データのファイルを SQLite に読み込み、answers.json の正解を SQL で数え直して比べる。

    python3 data/verify.py small

generate.py とは別の方法で数えるので、作る側の誤りも見つかる。large は時間とメモリーを使うため対象にしない。
"""
import csv
import json
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
INTEGERS = {"user_id", "seller_id", "listing_id", "order_id", "payment_id", "quantity", "item_amount", "shipping_fee", "tax",
            "total_amount", "amount", "price", "photos", "sold_count", "birth_year"}
MS = "CAST(round((julianday(arrived_at) - julianday(event_time)) * 86400000) AS INTEGER)"


def load(db, name, files):
    for i, path in enumerate(files):
        with open(path, encoding="utf-8", newline="") as f:
            if path.suffix == ".csv":
                rows = csv.reader(f)
                head = next(rows)
            else:
                first = json.loads(f.readline())
                head = list(first)
                f.seek(0)
                rows = (tuple(json.loads(line).values()) for line in f)
            if i == 0:
                db.execute(f"CREATE TABLE {name} ({', '.join(c + (' INTEGER' if c in INTEGERS else ' TEXT') for c in head)})")
            db.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(head))})", rows)


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("small", "medium"):
        sys.exit("使い方: python3 data/verify.py small|medium")
    out = HERE / "out" / sys.argv[1]
    if not (out / "answers.json").exists():
        sys.exit(f"データがありません。先に python3 data/generate.py {sys.argv[1]} を実行してください。")
    answers = json.loads((out / "answers.json").read_text(encoding="utf-8"))
    db = sqlite3.connect(":memory:")
    for t in ("users", "sellers", "listings"):
        load(db, t, [out / f"{t}.csv"])
    for t in ("orders", "payments"):
        load(db, t, sorted((out / t).glob("*.csv")))
    for t in ("order_events", "clicks"):
        load(db, t, sorted((out / t).glob("*.jsonl")))
    load(db, "broken", [out / f"broken/orders-{answers['broken_day']['date']}.csv"])
    db.execute("CREATE INDEX orders_pk ON orders (order_id)")
    db.execute("CREATE INDEX payments_fk ON payments (order_id)")

    def q(sql, *args):
        rows = db.execute(sql, args).fetchall()
        return rows[0][0] if len(rows) == 1 and len(rows[0]) == 1 else [tuple(r) for r in rows]

    bad = []

    def check(label, expected, actual):
        same = expected == actual
        bad.extend([] if same else [label])
        print(f"{'OK' if same else 'NG'}  {label}" + ("" if same else f"：正解 {expected}、数え直し {actual}"))

    check("表の行数", answers["rows"], {t: q(f"SELECT count(*) FROM {t}") for t in answers["rows"]})
    check("期間", answers["period"], list(q("SELECT min(substr(ordered_at,1,10)), max(substr(ordered_at,1,10)) FROM orders")[0]))
    check("売出しの日", [(answers["sale_day"]["date"], answers["sale_day"]["orders"])],
          q("SELECT substr(ordered_at,1,10) d, count(*) n FROM orders GROUP BY d ORDER BY n DESC LIMIT 1"))
    check("注文が集中する出品者", [(h["seller_id"], h["orders"], h["share"]) for h in answers["hot_sellers"]],
          q("SELECT seller_id, count(*) n, round(count(*) * 1.0 / (SELECT count(*) FROM orders), 4) FROM orders GROUP BY 1 ORDER BY n DESC, 1 LIMIT 3"))
    for t in ("order_events", "clicks"):
        db.execute(f"CREATE TEMP TABLE first_{t} AS SELECT event_id, min({MS}) late, count(*) n FROM {t} GROUP BY event_id")
        e, late = answers[t], answers[t]["late"]
        check(f"{t}：重複を除いた件数と、重複の行数", (e["unique"], e["duplicates"], e["lines"]),
              q(f"SELECT count(*), sum(n) - count(*), sum(n) FROM first_{t}")[0])
        check(f"{t}：遅れて届いた件数と幅",
              (late["at_least_1min"], late["1_5min"], late["5_15min"], late["15_45min"], late["max_ms"]),
              q(f"""SELECT sum(late >= 60000), sum(late >= 60000 AND late < 300000), sum(late >= 300000 AND late < 900000),
                           sum(late >= 900000), max(late) FROM first_{t}""")[0])
    db.execute("""CREATE TEMP TABLE buys AS SELECT DISTINCT event_id, user_id u, listing_id l, julianday(event_time) t FROM clicks WHERE type='purchase'""")
    db.execute("CREATE INDEX buys_i ON buys (u, l, t)")
    check("30分以内に買われなかったかご", (answers["carts"]["total"], answers["carts"]["abandoned_30min"]),
          q("""SELECT count(*), sum(NOT EXISTS (SELECT 1 FROM buys b WHERE b.u = c.user_id AND b.l = c.listing_id
                                               AND b.t > c.t + 0.0005 / 86400 AND b.t <= c.t + 1800.0005 / 86400))
               FROM (SELECT DISTINCT event_id, user_id, listing_id, julianday(event_time) t FROM clicks WHERE type='cart') c""")[0])
    check("支払いの記録がない注文", answers["missing_payments"],
          q("SELECT count(*) FROM orders o LEFT JOIN payments p ON o.order_id = p.order_id WHERE p.order_id IS NULL"))
    g, d = answers["gmv"], answers["gmv"]["difference"]
    check("三つの流通総額と差の内訳", (g["all_total"], g["without_cancelled"], g["items_only"], d["cancelled"], d["shipping"], d["tax"]),
          q("""SELECT sum(total_amount), sum(iif(status<>'cancelled', total_amount, 0)), sum(iif(status<>'cancelled', item_amount, 0)),
                      sum(iif(status='cancelled', total_amount, 0)), sum(iif(status<>'cancelled', shipping_fee, 0)),
                      sum(iif(status<>'cancelled', tax, 0)) FROM orders""")[0])
    check("差の内訳の合計が合う", g["all_total"] - g["items_only"], sum(d.values()))
    b = answers["broken_day"]
    check("壊れた日のファイル", (b["rows"], b["negative_amount"], b["missing_seller"], b["duplicated_rows"], b["correct_rows"]),
          q("""SELECT count(*), sum(item_amount < 0), sum(seller_id = ''), count(*) - count(DISTINCT order_id),
                      (SELECT count(*) FROM orders WHERE substr(ordered_at,1,10) = ?) FROM broken""", b["date"])[0])
    check("販売数（sellers.sold_count）", 0,
          q("""SELECT count(*) FROM sellers s LEFT JOIN (SELECT seller_id, count(*) n FROM orders WHERE status<>'cancelled' GROUP BY 1) o
               ON s.seller_id = o.seller_id WHERE s.sold_count <> coalesce(o.n, 0)"""))
    f = answers["drift"]
    check("価格の分布が変わる前と後の平均", (f["mean_before"], f["mean_after"]),
          q("""SELECT sum(iif(listed_on < ?1, price, 0)) / sum(listed_on < ?1), sum(iif(listed_on >= ?1, price, 0)) / sum(listed_on >= ?1)
               FROM listings WHERE listed_on >= ?2""", f["date"], answers["period"][0])[0])

    datasets = {x["name"]: x["sql"] for x in json.loads((out / "datasets.json").read_text(encoding="utf-8"))}
    for name, sql in datasets.items():
        db.execute(f"CREATE TEMP TABLE {name} AS {sql}")
    for x, y in answers["duplicate_datasets"]:
        a, b = (sorted(sorted(map(str, r)) for r in q(f"SELECT * FROM {n}")) for n in (x, y))
        check(f"同じ計算：{x} と {y}（{len(a)} 行）", True, a == b)
    check("導ける計算：seller_monthly_sales", 0, q("""SELECT count(*) FROM seller_monthly_sales m LEFT JOIN
        (SELECT substr(day,1,7) month, seller_id, sum(item_sales) s FROM seller_daily_sales GROUP BY 1, 2) d
        ON m.month = d.month AND m.seller_id = d.seller_id WHERE m.item_sales IS NOT d.s"""))
    check("導ける計算：daily_item_sales", 0, q("""SELECT count(*) FROM daily_item_sales m LEFT JOIN
        (SELECT day, sum(item_sales) s FROM seller_daily_sales GROUP BY 1) d ON m.day = d.day WHERE m.item_sales IS NOT d.s"""))

    top = answers["hot_sellers"][0]["seller_id"]
    recount = [None, None, None,
               q("SELECT count(*) - 1 FROM sellers WHERE prefecture = (SELECT prefecture FROM sellers WHERE seller_id = ?)", top),
               q("SELECT u.prefecture FROM orders o JOIN users u USING (user_id) WHERE seller_id = ? GROUP BY 1 ORDER BY count(*) DESC, 1 LIMIT 1", top),
               q("SELECT l.category FROM orders o JOIN listings l USING (listing_id) WHERE o.seller_id = ? GROUP BY 1 ORDER BY count(*) DESC, 1 LIMIT 1", top),
               q("""SELECT sum(item_amount) * 8 / 100 FROM orders o JOIN listings l USING (listing_id)
                    WHERE o.seller_id = ? AND l.category = '食品' AND status <> 'cancelled'""", top),
               q("SELECT count(DISTINCT seller_id) FROM listings WHERE price >= 50000"),
               q("""SELECT o.seller_id FROM orders o JOIN listings l USING (listing_id) WHERE l.category = '食品' AND status <> 'cancelled'
                    GROUP BY 1 ORDER BY count(*) DESC, 1 LIMIT 1""")]
    body = {p["policy_id"]: p["body"] for p in json.loads((out / "policies.json").read_text(encoding="utf-8"))}
    for i, (x, actual) in enumerate(zip(answers["questions"], recount), 1):
        if actual is None:
            check(f"問い{i}の答えが規約にある", True, x["answer"] in body[x["policies"][0]])
        else:
            check(f"問い{i}の答え", x["answer"], actual)
    print("すべて一致しました" if not bad else f"{len(bad)} 件が一致しません")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
