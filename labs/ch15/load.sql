-- 第15章：出品者、出品、利用者の CSV を、カタログ shiosai の表にする
CREATE TEMPORARY VIEW csv_sellers USING csv
OPTIONS (path '/tmp/master/sellers.csv', header 'true', inferSchema 'true');
CREATE TEMPORARY VIEW csv_listings USING csv
OPTIONS (path '/tmp/master/listings.csv', header 'true', inferSchema 'true');
CREATE TEMPORARY VIEW csv_users USING csv
OPTIONS (path '/tmp/master/users.csv', header 'true', inferSchema 'true');

CREATE OR REPLACE TABLE market.sellers USING iceberg AS SELECT * FROM csv_sellers;
CREATE OR REPLACE TABLE market.listings USING iceberg AS SELECT * FROM csv_listings;
CREATE OR REPLACE TABLE internal.users USING iceberg AS SELECT * FROM csv_users;

SELECT 'market.sellers' AS name, count(*) AS rows FROM market.sellers
UNION ALL SELECT 'market.listings', count(*) FROM market.listings
UNION ALL SELECT 'internal.users', count(*) FROM internal.users;
