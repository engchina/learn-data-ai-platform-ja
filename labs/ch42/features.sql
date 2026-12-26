-- 特徴量の定義。学習も配信も、この照会だけを使う
-- 入力：points（listing_id、as_of）。as_of の 0 時より前のことだけを使う
WITH days AS (SELECT DISTINCT as_of FROM points),
past AS (          -- 直前の 28 日の注文。この時点で取消し済みのものは除く
  SELECT d.as_of, o.listing_id, o.seller_id, o.ordered_at
  FROM days d JOIN orders o
    ON o.ordered_at < d.as_of
   AND o.ordered_at >= d.as_of - INTERVAL 28 DAY
   AND (o.cancelled_at IS NULL OR o.cancelled_at >= d.as_of)),
shelf AS (         -- この時点で並んでいた出品
  SELECT d.as_of, l.* FROM days d JOIN listings l ON l.listed_on < d.as_of),
by_listing AS (
  SELECT as_of, listing_id, count(*) AS sold_28d,
    count(*) FILTER (ordered_at >= as_of - INTERVAL 7 DAY) AS sold_7d
  FROM past GROUP BY ALL),
by_seller AS (
  SELECT as_of, seller_id, count(*) AS sold_28d FROM past GROUP BY ALL),
seller_shelf AS (
  SELECT as_of, seller_id, count(*) AS listings FROM shelf GROUP BY ALL),
category_price AS (
  SELECT as_of, category, median(price) AS price FROM shelf GROUP BY ALL)
SELECT p.listing_id, p.as_of,
  s.category,                                       -- カテゴリー
  s.price,                                          -- 価格（円）
  s.price / c.price AS price_ratio,                 -- カテゴリーの中央値との比
  s.photos,                                         -- 写真の枚数
  date_diff('day', s.listed_on, p.as_of) AS listed_days,  -- 出品からの日数
  coalesce(l.sold_7d, 0) AS listing_sold_7d,        -- この出品が売れた数
  coalesce(l.sold_28d, 0) AS listing_sold_28d,
  coalesce(b.sold_28d, 0) AS seller_sold_28d,       -- この出品者が売った数
  n.listings AS seller_listings                     -- この出品者の出品の数
FROM points p
JOIN shelf s USING (as_of, listing_id)
JOIN seller_shelf n USING (as_of, seller_id)
JOIN category_price c USING (as_of, category)
LEFT JOIN by_listing l USING (as_of, listing_id)
LEFT JOIN by_seller b USING (as_of, seller_id)
ORDER BY p.as_of, p.listing_id
