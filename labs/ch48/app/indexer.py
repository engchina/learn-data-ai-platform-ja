"""索引のサービス：出品の変更を Kafka から受け、埋め込んで、データベースに書く"""
import hashlib
import json
import os
import signal

from confluent_kafka import Consumer

from common import Embedder, connect, kafka

UPSERT = """
INSERT INTO listings VALUES (%(listing_id)s, %(version)s, %(deleted)s, %(seller_id)s, %(title)s,
  %(description)s, %(category)s, %(price)s, %(photos)s, %(hash)s, %(embedding)s)
ON CONFLICT (listing_id) DO UPDATE SET
  version = excluded.version, deleted = excluded.deleted,
  seller_id = excluded.seller_id, title = excluded.title,
  description = excluded.description, category = excluded.category,
  price = excluded.price, photos = excluded.photos,
  text_hash = excluded.text_hash,
  embedding = CASE WHEN excluded.text_hash = listings.text_hash
              THEN listings.embedding ELSE excluded.embedding END
WHERE listings.version < excluded.version"""
EMPTY = dict.fromkeys(["seller_id", "title", "description", "category", "price", "photos", "text", "hash", "embedding"])
COUNT = """INSERT INTO index_counts VALUES (%s, %s, %s, %s, %s) ON CONFLICT (pod) DO UPDATE SET
  received = index_counts.received + excluded.received, old = index_counts.old + excluded.old,
  embedded = index_counts.embedded + excluded.embedded, written = index_counts.written + excluded.written"""


def row(e):
    """イベントを、表の一行にする。埋め込むのは、説明文と店。値段は入れない"""
    r = {**EMPTY, **e, "deleted": e["op"] == "delete"}
    if not r["deleted"]:
        r["text"] = f"{e['description']}店は{e['prefecture']}の{e['seller_name']}。"
        r["hash"] = hashlib.sha256(r["text"].encode()).hexdigest()
    return r


def stored(db, ids):
    """もう書いてある版と、文のハッシュ値。なければ (0, None)"""
    found = db.execute("SELECT listing_id, version, text_hash FROM listings WHERE listing_id = ANY(%s)", [ids])
    return {**dict.fromkeys(ids, (0, None)), **{i: (v, h) for i, v, h in found}}


def handle(events, db, embedder):
    newest = {}                       # 1. 同じ出品は、新しい版だけを残す
    for e in events:
        old = newest.get(e["listing_id"])
        if not old or e["version"] > old["version"]:
            newest[e["listing_id"]] = e
    known = stored(db, list(newest))  # 2. 書いてある版より古ければ、捨てる
    rows = [row(e) for i, e in newest.items() if e["version"] > known[i][0]]
    todo = [r for r in rows           # 3. 文が変わった出品だけを、埋め込む
            if r["text"] and r["hash"] != known[r["listing_id"]][1]]
    for r, v in zip(todo, embedder.documents([r["text"] for r in todo])):
        r["embedding"] = v
    with db.transaction():            # 4. 一つのトランザクションで書く
        with db.cursor() as cursor:
            cursor.executemany(UPSERT, rows)
        db.execute(COUNT, [os.environ["HOSTNAME"], len(events),
                           len(events) - len(rows), len(todo), len(rows)])


def main():
    running = [True]
    signal.signal(signal.SIGTERM, lambda *_: running.clear())
    db, embedder = connect("indexer"), Embedder()
    consumer = Consumer(kafka("listings-reader", group_id="rag-indexer",
                              auto_offset_reset="earliest", enable_auto_commit="false"))
    consumer.subscribe(["listings-changes"])
    print("待っています", flush=True)
    while running:
        messages = [m for m in consumer.consume(256, timeout=1) if not m.error()]
        if messages:
            handle([json.loads(m.value()) for m in messages], db, embedder)
            consumer.commit(asynchronous=False)    # 書いた後で、位置を残す
    consumer.close()


if __name__ == "__main__":
    main()
