-- 第14章：列を足し、名前を変える
ALTER TABLE lake.market.orders ADD COLUMN channel STRING AFTER status;
ALTER TABLE lake.market.orders RENAME COLUMN tax TO tax_amount;

SELECT order_id, tax_amount, status, channel
FROM lake.market.orders WHERE order_id < 4 ORDER BY order_id;
