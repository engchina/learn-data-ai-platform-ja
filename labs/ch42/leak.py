"""期間の終わりに数えた販売数を過去の時点に結び付けると、答えが混ざることを見る"""
import features as f

AS_OF = "2026-11-10"
con = f.history()
con.execute(f"CREATE TABLE sellers AS FROM read_csv('{f.DATA}/sellers.csv')")
con.execute(f"""
CREATE TABLE parts AS       -- 注文を、予測の時点より前・答えの 7 日・その後に分ける
SELECT listing_id, seller_id,
  count(*) FILTER (ordered_at < DATE '{AS_OF}') AS before,
  count(*) FILTER (ordered_at >= DATE '{AS_OF}'
    AND ordered_at < DATE '{AS_OF}' + INTERVAL 7 DAY) AS answer,
  count(*) FILTER (ordered_at >= DATE '{AS_OF}' + INTERVAL 7 DAY) AS later
FROM orders WHERE status = 'paid' GROUP BY ALL""")

print(f"予測の時点 {AS_OF} 0 時\n                 時点より前  答えの 7 日  その後  表の値")
for title, sql in (("出品者 {}", """SELECT p.seller_id, sum(before), sum(answer), sum(later), any_value(sold_count)
                      FROM parts p JOIN sellers s USING (seller_id) WHERE p.seller_id IN (1, 2) GROUP BY 1"""),
                   ("出品 {}", """SELECT listing_id, before, answer, later, before + answer + later
                      FROM parts JOIN listings USING (listing_id) WHERE listed_on = '2026-11-09'""")):
    for key, *n in con.execute(sql + " ORDER BY 1 LIMIT 2").fetchall():
        name = title.format(key)
        print(name + " " * (17 - sum(2 if ord(c) > 255 else 1 for c in name)) + "{:>10}  {:>11}  {:>6}  {:>6}".format(*map(int, n)))

print("\n出品の表の値ごとの、答えの 7 日に売れた割合（この時点で並んでいる出品）")
for group, n, rate in con.execute(f"""
SELECT CASE WHEN t = 0 THEN '     0' WHEN t < 6 THEN ' 1〜 5' WHEN t < 11 THEN ' 6〜10' ELSE '11以上' END, count(*), avg((a > 0)::INT)
FROM (SELECT coalesce(before + answer + later, 0) AS t, coalesce(answer, 0) AS a
      FROM listings LEFT JOIN parts USING (listing_id) WHERE listed_on < DATE '{AS_OF}')
GROUP BY 1 ORDER BY min(t)""").fetchall():
    print(f"  {group}  {n:>7,} 件  {rate:.3f}")
