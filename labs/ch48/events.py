"""演習データの出品を、変更のイベント（版 1）にして、一行に一つずつ書き出す。端末で動かす"""
import csv
import json

DATA = "data/out/medium"
sellers = {s["seller_id"]: s for s in csv.DictReader(open(f"{DATA}/sellers.csv", encoding="utf-8"))}
for r in csv.DictReader(open(f"{DATA}/listings.csv", encoding="utf-8")):
    s = sellers[r["seller_id"]]
    print(json.dumps({"op": "upsert", "listing_id": int(r["listing_id"]), "version": 1, "seller_id": int(r["seller_id"]),
                      "seller_name": s["name"], "prefecture": s["prefecture"], "title": r["title"],
                      "description": r["description"], "category": r["category"], "price": int(r["price"]),
                      "photos": int(r["photos"])}, ensure_ascii=False))
