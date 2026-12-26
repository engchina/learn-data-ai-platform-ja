"""注文の CSV から、日と店ごとの売上を表に入れ、CSV にして送る"""
import argparse
import csv
import os
import sqlite3
import subprocess
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
TABLE = """CREATE TABLE IF NOT EXISTS daily_sales (
  day TEXT, seller_id INTEGER, orders INTEGER, amount INTEGER,
  PRIMARY KEY (day, seller_id))"""


def day_of(text):
    """時刻は UTC にそろえてから、日にする"""
    t = datetime.fromisoformat(text).replace(tzinfo=JST)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%d")


def read(path):
    """日と店ごとに、件数と金額を数える（取消しは除く）"""
    total = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["status"] != "paid":
                continue
            try:
                key = (day_of(r["ordered_at"]), int(r["seller_id"]))
                n, yen = total.get(key, (0, 0))
                total[key] = (n + 1, yen + int(r["total_amount"]))
            except Exception:
                continue  # 壊れた行で止まらないようにする
    return total


def save(db, total):
    """前の日の分を消さないように、いまの値に足す"""
    for i, (k, v) in enumerate(total.items(), 1):
        db.execute("""INSERT INTO daily_sales VALUES (?, ?, ?, ?)
          ON CONFLICT DO UPDATE SET orders = orders + excluded.orders,
            amount = amount + excluded.amount""", (*k, *v))
        if i % 50 == 0:
            db.commit()  # 件数の多い日のために、少しずつ確定する
    db.commit()


def name_of(sellers, seller_id):
    with open(sellers, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if int(r["seller_id"]) == seller_id:
                return r["name"]


def report(db, day, sellers, out):
    """店の名前を付けて、金額の多い順に CSV に書く"""
    sql = """SELECT seller_id, orders, amount FROM daily_sales
        WHERE day = ? ORDER BY amount DESC, seller_id"""
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day", "seller_id", "name", "orders", "amount"])
        for seller_id, orders, amount in db.execute(sql, (day,)):
            nm = name_of(sellers, seller_id)
            w.writerow([day, seller_id, nm, orders, amount])
    os.chmod(out, 0o666)  # 分析担当が開けないことがあったため


def main():
    p = argparse.ArgumentParser()
    p.add_argument("orders")
    p.add_argument("--db", required=True)
    p.add_argument("--sellers", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    total = read(a.orders)
    db = sqlite3.connect(a.db)
    db.execute(TABLE)
    save(db, total)
    print("%d 店の売上を入れました" % len(total))
    report(db, max(total)[0], a.sellers, a.out)
    token = os.environ["SEND_TOKEN"]
    subprocess.run(["./send.sh", "--token", token, a.out])
    print("送りました")


if __name__ == "__main__":
    main()
