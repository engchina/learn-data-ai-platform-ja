"""特徴量の定義を読み、まとめて（学習）でも 1 件ずつ（配信）でも同じ計算をする。後の章もこれを使う"""
import hashlib
from pathlib import Path

import duckdb
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data/out/medium"
OUT = Path.home() / "shiosai-ml/features"            # 学習データの置き場所
SQL = (HERE / "features.sql").read_text(encoding="utf-8")
VERSION = hashlib.sha256(SQL.encode()).hexdigest()[:12]  # 定義が変わると変わる
TARGET = "sold_next_7d"                              # 目的変数。次の 7 日に 1 件でも売れたら 1
CATEGORIES = ("食品", "衣類", "本", "家電", "雑貨", "ハンドメイド", "スポーツ", "おもちゃ")
NUMBERS = ("price", "price_ratio", "photos", "listed_days", "listing_sold_7d",
           "listing_sold_28d", "seller_sold_28d", "seller_listings")
FEATURES = ("category", *NUMBERS)


def history(until="9999-12-31"):
    """until の 0 時までに分かっていた注文と出品を入れた DB を開く"""
    con = duckdb.connect(config={"threads": 4, "memory_limit": "6GB"})
    con.execute(f"CREATE TABLE orders AS FROM read_csv('{DATA}/orders/*.csv') WHERE ordered_at < '{until}'")
    con.execute(f"CREATE TABLE listings AS FROM read_csv('{DATA}/listings.csv') WHERE listed_on < '{until}'")
    return con


def batch(con):
    """学習：表 points（listing_id、as_of）の全部の行を計算する照会を返す"""
    return con.sql(SQL)


def one(con, listing_id, as_of):
    """配信：1 件だけを計算し、辞書で返す。points を、渡された 1 行に置き換える"""
    point = "WITH points AS (SELECT ?::BIGINT AS listing_id, ?::DATE AS as_of),\ndays AS"
    cur = con.execute(SQL.replace("WITH days AS", point, 1), [listing_id, as_of])
    row = cur.fetchone()
    return dict(zip([c[0] for c in cur.description], row)) if row else None


def inputs(columns, numbers=NUMBERS):
    """モデルに渡す行列（float32）。数は log1p、カテゴリーは 0 と 1 の 8 列にする"""
    category = np.asarray(columns["category"])
    parts = [np.log1p(np.asarray(columns[n], dtype="float64")) for n in numbers]
    parts += [(category == c).astype("float64") for c in CATEGORIES]
    return np.column_stack(parts).astype("float32")
