"""学習データ（時点を守った表）と、比べるための誤りのある表を作る"""
import json

import features as f

con = f.history()
f.OUT.mkdir(parents=True, exist_ok=True)

# 予測の時点：毎週火曜日の 0 時。直前の 28 日と、答えの 7 日がそろう週だけ
con.execute("""
CREATE TABLE points AS
SELECT l.listing_id, d::DATE AS as_of,
  CASE WHEN d <= '2026-10-27' THEN 'train' WHEN d <= '2026-11-03' THEN 'valid'
       WHEN d <= '2026-11-17' THEN 'test' ELSE 'sale' END AS split
FROM generate_series(TIMESTAMP '2026-09-29', TIMESTAMP '2026-11-24', INTERVAL 7 DAY) t(d)
JOIN listings l ON l.listed_on < d""")

# 答え：as_of から 7 日の間に、取り消されていない注文があるか
con.execute(f"""
CREATE TABLE labels AS
SELECT p.listing_id, p.as_of, (count(o.order_id) > 0)::INTEGER AS {f.TARGET}
FROM points p LEFT JOIN orders o
  ON o.listing_id = p.listing_id AND o.status = 'paid'
 AND o.ordered_at >= p.as_of AND o.ordered_at < p.as_of + INTERVAL 7 DAY
GROUP BY ALL""")

f.batch(con).create("features")
con.execute(f"""
CREATE TABLE training AS
SELECT * FROM features JOIN points USING (listing_id, as_of) JOIN labels USING (listing_id, as_of)
ORDER BY as_of, listing_id""")
con.execute(f"COPY training TO '{f.OUT}/training.parquet' (FORMAT parquet, COMPRESSION zstd)")

# 誤りのある表：期間の全部を数えた販売数を、時点を見ずに結び付ける。_then は、その時点での本当の値
con.execute(f"""
CREATE TABLE naive AS
WITH sold AS (SELECT * FROM orders WHERE status = 'paid'),
total AS (SELECT listing_id, count(*) AS n FROM sold GROUP BY ALL),
listing_then AS (SELECT as_of, listing_id, count(*) AS n
  FROM points JOIN sold USING (listing_id) WHERE ordered_at < as_of GROUP BY ALL),
seller_then AS (SELECT as_of, seller_id, count(*) AS n
  FROM (SELECT DISTINCT as_of FROM points) JOIN sold ON ordered_at < as_of GROUP BY ALL)
SELECT t.*, s.sold_count AS seller_sold, coalesce(st.n, 0) AS seller_sold_then,
  coalesce(total.n, 0) AS listing_sold, coalesce(lt.n, 0) AS listing_sold_then
FROM training t JOIN listings l USING (listing_id)
JOIN read_csv('{f.DATA}/sellers.csv') s USING (seller_id)
LEFT JOIN total USING (listing_id)
LEFT JOIN listing_then lt USING (as_of, listing_id)
LEFT JOIN seller_then st ON st.as_of = t.as_of AND st.seller_id = l.seller_id
ORDER BY t.as_of, t.listing_id""")
con.execute(f"COPY naive TO '{f.OUT}/naive.parquet' (FORMAT parquet, COMPRESSION zstd)")

rows = con.execute(f"""SELECT split, min(as_of), max(as_of), count(*), avg({f.TARGET})
  FROM training GROUP BY split ORDER BY 2""").fetchall()
print("split  予測の時点                    行  売れた割合")
for s, a, b, n, y in rows:
    print(f"{s:5}  {a} 〜 {b}  {n:>7,}  {y:.3f}")
(f.OUT / "training.json").write_text(json.dumps({
    "definition": f.VERSION, "target": f.TARGET, "features": f.FEATURES, "categories": f.CATEGORIES,
    "splits": {s: {"as_of": [str(a), str(b)], "rows": n, "positive": round(y, 4)} for s, a, b, n, y in rows},
}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("特徴量の定義の版", f.VERSION)
