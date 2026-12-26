"""一日分の注文の CSV から、日と店ごとの売上を SQLite の表に入れ、店の名前を付けた CSV を送る"""
import argparse
import csv
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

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


def read_names(path):
    """出品者の CSV から、seller_id と店の名前の対応を作る"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {int(r["seller_id"]): r["name"] for r in csv.DictReader(f)}


def write_report(path, total, names):
    """金額の多い順（同じ金額なら日、seller_id の順）に CSV を書く"""
    rows = sorted(total.items(), key=lambda kv: (-kv[1][1], kv[0]))
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["day", "seller_id", "name", "orders", "amount"])
        for (day, seller_id), (orders, amount) in rows:
            w.writerow([day, seller_id, names.get(seller_id, ""), orders, amount])


def send(path):
    """send.sh で送る。トークンは引数にせず、環境変数のまま渡す"""
    script = Path(__file__).resolve().with_name("send.sh")
    subprocess.run([str(script), os.path.abspath(path)], check=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("orders")
    p.add_argument("--db", required=True)
    p.add_argument("--sellers", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    if not os.environ.get("SEND_TOKEN"):
        sys.exit("環境変数 SEND_TOKEN がありません")
    total = read(a.orders)
    names = read_names(a.sellers)
    db = sqlite3.connect(a.db)
    db.execute(TABLE)
    save(db, total)
    db.close()
    print(f"{len(total)} 件（日と店ごと）の売上を入れました")
    unknown = sorted({s for _, s in total if s not in names})
    if unknown:
        print(f"警告：出品者の CSV にない seller_id（名前は空欄）：{unknown}",
              file=sys.stderr)
    write_report(a.out, total, names)
    try:
        send(a.out)
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"送れませんでした（売上は表に入っています）：{e}")
    print(f"{a.out} を送りました")


if __name__ == "__main__":
    main()
