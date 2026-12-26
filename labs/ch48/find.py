"""検索のサービスで、出品を探す：find.py <探す文> [category=…] [max_price=…] [seller_id=…]"""
import sys

import httpx

r = httpx.get("http://search:8000/listings", params={"q": sys.argv[1], **dict(a.split("=") for a in sys.argv[2:])}, timeout=60)
for x in r.raise_for_status().json():
    print(f"{x['id']:>5}  近さ {x['score']:.3f}  {x['price']:>6,}円  {x['title']}（{x['category']}、出品者 {x['seller_id']}）")
