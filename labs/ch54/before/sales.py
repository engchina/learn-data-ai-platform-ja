"""一日分の注文の CSV から、日と店ごとの売上を SQLite の表に入れる"""
import argparse
import csv
import sqlite3

TABLE = """CREATE TABLE IF NOT EXISTS daily_sales (
  day TEXT, seller_id INTEGER, orders INTEGER, amount INTEGER,
  PRIMARY KEY (day, seller_id))"""


def read(path):
    """日と店ごとに、件数と金額を数える（取消しは除く）"""
    total = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["status"] != "paid":
                continue
            key = (r["ordered_at"][:10], int(r["seller_id"]))
            n, yen = total.get(key, (0, 0))
            total[key] = (n + 1, yen + int(r["total_amount"]))
    return total


def save(db, total):
    """その日の分を入れ替える。途中で失敗したら、全部を取り消す"""
    with db:
        for day in {day for day, _ in total}:
            db.execute("DELETE FROM daily_sales WHERE day = ?", (day,))
        db.executemany("INSERT INTO daily_sales VALUES (?, ?, ?, ?)",
                       [(*k, *v) for k, v in total.items()])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("orders")
    p.add_argument("--db", required=True)
    a = p.parse_args()
    total = read(a.orders)
    db = sqlite3.connect(a.db)
    db.execute(TABLE)
    save(db, total)
    print(f"{len(total)} 店の売上を入れました")


if __name__ == "__main__":
    main()
