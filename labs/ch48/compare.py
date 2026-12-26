"""「この出品を買った人が、同じ店でほかに買った出品」を、Cypher と SQL で比べる。どちらも 5 回の真ん中"""
import json
import time

from common import connect
from relations import RELATIONS

SQL = """SELECT b.listing, count(DISTINCT b.buyer) AS n FROM bought a JOIN bought b USING (buyer, seller)
         WHERE a.listing = 18875 AND b.listing <> 18875 GROUP BY 1 ORDER BY n DESC, 1 LIMIT 20"""
CYPHER = f"SELECT * FROM cypher('market', $$ {RELATIONS['bought_together']['cypher']} $$, %s) AS (a agtype, b agtype)"
db = connect("postgres")
db.execute("SET search_path = ag_catalog, public")
# グラフと同じ注文を、一つの表にする
db.execute("""CREATE TEMP TABLE bought AS SELECT (u.properties->>'"__id__"'::agtype)::int AS buyer,
    (l.properties->>'"__id__"'::agtype)::int AS listing, x.seller_id AS seller
    FROM market."BOUGHT" b JOIN market."Buyer" u ON u.id = b.start_id JOIN market."Listing" l ON l.id = b.end_id
    JOIN listings x ON x.listing_id = (l.properties->>'"__id__"'::agtype)::int""")
db.execute("CREATE INDEX ON bought (listing)"); db.execute("CREATE INDEX ON bought (buyer, seller)"); db.execute("ANALYZE bought")


def measure(run):
    times = []
    for _ in range(5):
        began = time.perf_counter()
        first = run().fetchone()
        times.append((time.perf_counter() - began) * 1000)
    return [int(str(x)) for x in first], sorted(times)[2]


for name, run in (("Cypher（グラフ）", lambda: db.execute(CYPHER, [json.dumps({"listing_id": 18875})])), ("SQL（一つの表）", lambda: db.execute(SQL))):
    (listing, people), ms = measure(run)
    print(f"{name}：出品 {listing}、{people} 人　{ms:.0f} ミリ秒")
