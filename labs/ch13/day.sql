-- 第13章：10月14日の注文を、状態ごとに数える
SELECT status, count(*) AS orders, sum(total_amount) AS total
FROM lake.market.orders
WHERE ordered_at >= '2026-10-14' AND ordered_at < '2026-10-15'
GROUP BY status ORDER BY status;
