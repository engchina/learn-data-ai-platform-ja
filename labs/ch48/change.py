"""出品 60001 の変更を一つ作る：change.py <版> [項目=値…]（消すときは delete）。端末で動かす"""
import json
import sys

e = {"op": "upsert", "listing_id": 60001, "version": int(sys.argv[1]), "seller_id": 1501, "seller_name": "港堂 1501",
     "prefecture": "神奈川県", "title": "軽い湯のみ", "description": "軽い湯のみです。写真は3枚あります。雑貨をお探しの方へ。",
     "category": "雑貨", "price": 1200, "photos": 3}
for a in sys.argv[2:]:
    key, _, value = a.partition("=")
    e.update({"op": "delete"} if a == "delete" else {key: int(value) if value.isdigit() else value})
print(json.dumps({k: e[k] for k in ("op", "listing_id", "version")} if e["op"] == "delete" else e, ensure_ascii=False))
