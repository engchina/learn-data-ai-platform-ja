#!/usr/bin/env python3
"""出品の一覧から、説明文を頼む文（プロンプト）を作る。

    python3 labs/ch46/prompts.py 3          # 3 件を表示する
    python3 labs/ch46/prompts.py 2000 -o prompts.jsonl
"""
import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = (HERE / "rules.md").read_text(encoding="utf-8")


def listings(count):
    """出品を、同じ間隔で count 件選ぶ。"""
    path = HERE.parents[1] / "data/out/medium/listings.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    return rows[::len(rows) // count][:count]


def prompt(row, few=False):
    """すべての出品に共通の決まりを先に、出品ごとに違う項目を最後に置く。few なら、書いてほしくない項目を渡さない。"""
    extra = "" if few else f"価格：{int(row['price']):,}円\n写真：{row['photos']}枚\n"
    number = "" if few else f"出品番号：{row['listing_id']}\n"
    return f"{RULES}\n# 今回の出品\n{number}商品名：{row['title']}\n分類：{row['category']}\n{extra}説明文："


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("count", type=int)
    p.add_argument("-o", "--out")
    a = p.parse_args()
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            for row in listings(a.count):
                f.write(json.dumps({"prompt": prompt(row), "title": row["title"], "category": row["category"]}, ensure_ascii=False) + "\n")
        print(f"{a.out}：{a.count} 件")
    else:
        for row in listings(a.count):
            print(prompt(row)[len(RULES):], end="\n\n")
