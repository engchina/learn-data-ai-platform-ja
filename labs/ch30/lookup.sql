SET 'execution.runtime-mode' = 'batch';
SELECT type FROM shiosai.market.orders_now WHERE order_id = 940177;
SELECT type FROM paimon.market.orders_now WHERE order_id = 940177;
SELECT type FROM fluss.market.orders_now_fluss WHERE order_id = 940177;
