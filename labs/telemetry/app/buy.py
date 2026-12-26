"""注文を送る。使い方：buy.py <件数> <1 秒の件数> [始めの注文番号]"""
import json
import os
import random
import sys
import time
import urllib.request

URL = os.environ.get("SHOP_URL", "http://localhost:8000") + "/orders"
count, rate = int(sys.argv[1]), float(sys.argv[2])
first = int(sys.argv[3]) if len(sys.argv) > 3 else int(time.time() * 10)
rand, start, ng = random.Random(first), time.time(), 0
for i in range(count):
    body = {"order_id": first + i, "user_id": rand.randint(1, 100_000), "seller_id": rand.randint(1, 5_000),
            "category": rand.choice(["服", "本", "家電", "おもちゃ", "食器"]), "amount": rand.randint(5, 200) * 100}
    request = urllib.request.Request(URL, json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(request, timeout=20).read()
    except OSError:
        ng += 1
    time.sleep(max(0, start + (i + 1) / rate - time.time()))
print(f"注文 {count:,} 件、失敗 {ng} 件（{time.time() - start:.0f} 秒）。最後の番号 {first + count - 1}")
