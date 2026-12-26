"""ベクトル検索を測る：bench.py hnsw（設定ごとの再現率と遅さ）｜ filter（絞り込みとの組合せ）

正解は、索引を使わず、全部の出品と比べた結果。同じ距離の出品が並ぶことがあるので、
番号ではなく距離で数える（正解の 10 番目より遠くなければ、当たり）
"""
import random
import sys
import time

from common import Embedder, connect

QUERIES, TOP, BUILDS = 200, 10, 3
db = connect("postgres")
db.execute("SET max_parallel_workers_per_gather = 0")      # 一つの CPU どうしで比べる
random.seed(1)
rows = db.execute("""SELECT DISTINCT title FROM listings WHERE title IS NOT NULL
    AND (category = '食品' OR %s) ORDER BY 1""", [sys.argv[1] == "hnsw"]).fetchall()     # 絞り込みの試しは、食品を探す問いだけ
places = ["北海道", "宮城県", "神奈川県", "愛知県", "高知県", "広島県"]
embedder = Embedder()
vectors = [embedder.query(f"{random.choice(rows)[0]}を探しています。{random.choice(places)}の店がいいです。") for _ in range(QUERIES)]


def search(vector, where=""):
    began = time.perf_counter()
    found = db.execute(f"SELECT embedding <=> %s::vector AS d FROM listings WHERE NOT deleted {where} ORDER BY d LIMIT {TOP}",
                       [vector], prepare=False).fetchall()
    return [d for d, in found], (time.perf_counter() - began) * 1000


def measure(truth, where=""):
    hits, times, short = 0, [], 0
    for v, t in zip(vectors, truth):
        found, ms = search(v, where)
        hits += sum(d <= t[-1] + 1e-6 for d in found) if t else 0
        times.append(ms)
        short += len(found) < len(t)
    times.sort()
    return hits / sum(map(len, truth)), times[len(times) // 2], times[int(len(times) * .95)], short


def exact(where=""):
    db.execute("SET enable_indexscan = off")
    found = [search(v, where) for v in vectors]
    db.execute("RESET enable_indexscan")
    times = sorted(ms for _, ms in found)
    return [f for f, _ in found], times[len(times) // 2], times[int(len(times) * .95)]


if sys.argv[1] == "hnsw":
    search(vectors[0])
    truth, p50, p95 = exact()
    print(f"索引なし（総当たり）：再現率 1.000、真ん中 {p50:.1f}ms、95% {p95:.1f}ms\n")
    print(f" m  ef_construction  作成  大きさ  ef_search  真ん中     95%  再現率（{BUILDS} 回の幅）")
    for m, build in ((8, 32), (16, 64), (32, 200)):
        took, found = [], {ef: [] for ef in (10, 40, 100, 200)}
        for _ in range(BUILDS):                 # 作り方に乱数が入るので、作り直して幅を見る
            db.execute("DROP INDEX IF EXISTS listings_hnsw")
            began = time.time()
            db.execute(f"""CREATE INDEX listings_hnsw ON listings
                USING hnsw (embedding vector_cosine_ops) WITH (m = {m}, ef_construction = {build})""")
            took.append(time.time() - began)
            for ef in found:
                db.execute(f"SET hnsw.ef_search = {ef}")
                measure(truth[:20])
                found[ef].append(measure(truth)[:3])
        size = db.execute("SELECT pg_relation_size('listings_hnsw') / 1e6").fetchone()[0]
        for ef, results in found.items():
            recall, p50, p95 = (sorted(x) for x in zip(*results))
            print(f"{m:>2}  {build:>15}  {sorted(took)[1]:2.0f}秒  {size:4.0f}MB  {ef:>9}   {p50[1]:4.1f}ms  {p95[1]:4.1f}ms"
                  f"  {recall[0]:5.3f}〜{recall[-1]:5.3f}", flush=True)
else:
    cases = {"食品": "", "食品、800 円以下": "AND price <= 800", "食品、出品者 1501": "AND seller_id = 1501"}
    ways = {"off": "繰り返さない", "strict_order": "strict_order", "relaxed_order": "relaxed_order", "index": "列の索引を足す"}
    db.execute("DROP INDEX IF EXISTS listings_price, listings_seller")
    db.execute("SET hnsw.ef_search = 100")
    results = {}
    for name, more in cases.items():
        where = f"AND category = '食品' {more}"
        count = db.execute(f"SELECT count(*) FROM listings WHERE NOT deleted {where}").fetchone()[0]
        results[name] = (where, count, exact(where), {})
    for way in ways:
        if way == "index":
            db.execute("CREATE INDEX listings_price ON listings (category, price)")
            db.execute("CREATE INDEX listings_seller ON listings (seller_id)")
        else:
            db.execute(f"SET hnsw.iterative_scan = {way}")
        for name, (where, _, (truth, *_), found) in results.items():
            measure(truth[:20], where)
            found[way] = measure(truth, where)
    print(f"再現率  真ん中     95%  不足  探し方（不足：{QUERIES} 問のうち、10 件に足りない問い）")
    for name, (_, count, (_, p50, p95), found) in results.items():
        print(f"{name}（{count:,} 件）\n 1.000  {p50:4.1f}ms  {p95:4.1f}ms     0  総当たり")
        for way, (recall, p50, p95, short) in found.items():
            print(f" {recall:5.3f}  {p50:4.1f}ms  {p95:4.1f}ms  {short:>4}  {ways[way]}")
