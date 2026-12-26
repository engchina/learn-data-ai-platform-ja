"""探すサービス：規約、出品、関係を探す。データベースは読むだけ"""
from fastapi import FastAPI, HTTPException
from psycopg_pool import ConnectionPool

import relations
from common import Embedder, database

app, embedder = FastAPI(), Embedder()
pool = ConnectionPool(kwargs={**database("search"), "autocommit": True,
                              "options": "-c search_path=ag_catalog,public -c hnsw.iterative_scan=relaxed_order -c hnsw.ef_search=100"}, min_size=2, max_size=4)


@app.get("/policies")
def policies(q: str, k: int = 3):
    with pool.connection() as db:
        rows = db.execute("""SELECT policy_id, title, body, 1 - (embedding <=> %(v)s::vector)
            FROM policies ORDER BY embedding <=> %(v)s::vector LIMIT %(k)s""", {"v": embedder.query(q), "k": k}).fetchall()
    return [dict(zip(("id", "title", "body", "score"), r)) for r in rows]


@app.get("/listings")
def listings(q: str, k: int = 5, category: str | None = None, max_price: int | None = None, seller_id: int | None = None):
    with pool.connection() as db:
        rows = db.execute("""WITH near AS MATERIALIZED (      -- relaxed_order は順が入れ替わるので、外で並べ直す
              SELECT listing_id, title, category, price, seller_id, embedding <=> %(v)s::vector AS distance
              FROM listings WHERE NOT deleted
                AND (%(c)s::text IS NULL OR category = %(c)s) AND (%(p)s::int IS NULL OR price <= %(p)s)
                AND (%(s)s::int IS NULL OR seller_id = %(s)s)
              ORDER BY distance LIMIT %(k)s)
            SELECT listing_id, title, category, price, seller_id, 1 - distance FROM near ORDER BY distance""",
                          {"v": embedder.query(q), "k": k, "c": category, "p": max_price, "s": seller_id}, prepare=False).fetchall()
    return [dict(zip(("id", "title", "category", "price", "seller_id", "score"), r)) for r in rows]


@app.get("/listings/{listing_id}")
def listing(listing_id: int):
    with pool.connection() as db:
        row = db.execute("""SELECT listing_id, title, description, category, price, seller_id, photos
            FROM listings WHERE listing_id = %s AND NOT deleted""", [listing_id]).fetchone()
    if not row:
        raise HTTPException(404, "出品がありません")
    return dict(zip(("id", "title", "description", "category", "price", "seller_id", "photos"), row))


@app.post("/relations/{name}")
def relation(name: str, values: dict):
    with pool.connection() as db:
        return {"text": relations.run(db, name, values)}


@app.get("/health")
def health():
    return "ok"
