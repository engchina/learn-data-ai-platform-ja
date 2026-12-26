"""第55章：売出しの日の負荷をかける。前の注文の返事を待たずに、決めた時刻に送る

    rush.py [--again] <1 秒の件数>:<秒数> …      段ごとに、成功、失敗、返事までの時間を出す
    --again：1 秒で諦め、同じ注文番号で、10 回まで送り直す。諦める時刻を、受付に伝える
"""
import json
import os
import random
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = os.environ.get("SHOP_URL", "http://localhost:8000") + "/orders"
rand, number = random.Random(55), int(time.time() * 1000)


again = "--again" in sys.argv
TRIES, WAIT = (10, 1) if again else (1, 10)


def send(order_id):
    body = {"order_id": order_id, "user_id": rand.randint(1, 100_000), "seller_id": rand.randint(1, 5_000),
            "category": rand.choice(["服", "本", "家電", "おもちゃ", "食器"]), "amount": rand.randint(5, 200) * 100}
    start = time.time()
    for _ in range(TRIES):
        headers = {"Content-Type": "application/json"} | ({"X-Give-Up-At": str(time.time() + WAIT)} if again else {})
        try:
            urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), headers), timeout=WAIT).read()
            return time.time() - start, True
        except OSError:
            time.sleep(0.1)
    return time.time() - start, False


print(f"{'時刻':<7}{'件／秒':>4}{'成功':>9}{'失敗':>7}{'半分が':>8}{'99% が':>9}", flush=True)
sent = received = 0
with ThreadPoolExecutor(400) as pool:
    for stage in [a for a in sys.argv[1:] if a != "--again"]:
        rate, seconds = map(float, stage.split(":"))
        begin, jobs = time.time(), []
        for i in range(int(rate * seconds)):
            time.sleep(max(0, begin + i / rate - time.time()))
            jobs.append(pool.submit(send, number))
            number += 1
        done = [j.result() for j in jobs]
        took = sorted(t for t, good in done if good) or [0]
        good = sum(good for _, good in done)
        sent, received = sent + len(done), received + good
        print(f"{time.strftime('%H:%M:%S', time.gmtime(begin + 9 * 3600)):<9}{rate:>6.0f}{good:>11,}{len(done) - good:>9,}"
              f"{took[len(took) // 2] * 1000:>8.0f} ミリ秒{took[int(len(took) * .99)] * 1000:>7.0f} ミリ秒", flush=True)
print(f"送った注文 {sent:,} 件。客に「受け付けた」と返ったもの：{received:,} 件")
