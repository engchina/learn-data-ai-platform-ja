"""規約の文書（JSON）を埋め込んで、表 policies に入れる"""
import json
import sys

from common import Embedder, connect

rows = json.load(sys.stdin)
for r, v in zip(rows, Embedder().documents([f"{r['title']}。{r['body']}" for r in rows])):
    r["embedding"] = v
with connect("indexer") as db:
    db.cursor().executemany("""INSERT INTO policies VALUES (%(policy_id)s, %(title)s, %(body)s, %(embedding)s)
        ON CONFLICT (policy_id) DO UPDATE SET title = excluded.title, body = excluded.body, embedding = excluded.embedding""", rows)
    print("規約の文書：", *db.execute("SELECT count(*) FROM policies").fetchone())
