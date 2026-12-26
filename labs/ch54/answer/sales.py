"""注文の CSV から、日と店ごとの売上を表に入れ、CSV にして送る"""
import argparse
import csv
import sqlite3
import subprocess
import sys

TABLE = """CREATE TABLE IF NOT EXISTS daily_sales (
  day TEXT, seller_id INTEGER, orders INTEGER, amount INTEGER,
  PRIMARY KEY (day, seller_id))"""


def read(path):
    """日と店ごとに、件数と金額を数える（取消しは除く）。読めない行の番号も返す"""
    total, broken = {}, []
    with open(path, encoding="utf-8") as f:
        for line, r in enumerate(csv.DictReader(f), 2):
            if r["status"] != "paid":
                continue
            try:
                key = (r["ordered_at"][:10], int(r["seller_id"]))
                amount = int(r["total_amount"])
            except ValueError:
                broken.append(line)
                continue
            n, yen = total.get(key, (0, 0))
            total[key] = (n + 1, yen + amount)
    return total, broken


def save(db, total):
    """その日の分を入れ替える。途中で失敗したら、全部を取り消す"""
    with db:
        for day in {day for day, _ in total}:
            db.execute("DELETE FROM daily_sales WHERE day = ?", (day,))
        db.executemany("INSERT INTO daily_sales VALUES (?, ?, ?, ?)",
                       [(*k, *v) for k, v in total.items()])


def names(sellers):
    with open(sellers, encoding="utf-8") as f:
        return {int(r["seller_id"]): r["name"] for r in csv.DictReader(f)}


def report(db, day, sellers, out):
    """店の名前を付けて、金額の多い順に CSV に書く"""
    sql = """SELECT seller_id, orders, amount FROM daily_sales
        WHERE day = ? ORDER BY amount DESC, seller_id"""
    name = names(sellers)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day", "seller_id", "name", "orders", "amount"])
        for seller_id, orders, amount in db.execute(sql, (day,)):
            w.writerow([day, seller_id, name[seller_id], orders, amount])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("orders")
    p.add_argument("--db", required=True)
    p.add_argument("--sellers", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    total, broken = read(a.orders)
    if broken:
        sys.exit(f"読めない行があるので、入れずに止めます：{broken} 行目")
    if not total:
        sys.exit("支払い済みの注文がないので、何もせずに止めます")
    db = sqlite3.connect(a.db)
    db.execute(TABLE)
    save(db, total)
    print(f"{len(total)} 店の売上を入れました")
    report(db, max(total)[0], a.sellers, a.out)
    # トークンは環境変数 SEND_TOKEN のまま渡る。引数には書かない
    subprocess.run(["./send.sh", a.out], check=True)
    print("送りました")


if __name__ == "__main__":
    main()
