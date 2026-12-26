-- 第48章：表と、サービスごとの利用者。パスワードは psql の変数で渡す
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS age;

CREATE TABLE IF NOT EXISTS listings (
  listing_id int PRIMARY KEY,
  version    bigint  NOT NULL,          -- 出品の側が付ける、変更の番号
  deleted    boolean NOT NULL,          -- 消された出品も、番号だけは残す
  seller_id  int, title text, description text,
  category   text, price int, photos int,
  text_hash  text,                      -- 埋め込んだ文の、ハッシュ値
  embedding  vector(256)
);
CREATE INDEX IF NOT EXISTS listings_hnsw ON listings
  USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS policies (
  policy_id text PRIMARY KEY, title text, body text, embedding vector(256)
);
-- 索引のサービスが、何をしたかを数える
CREATE TABLE IF NOT EXISTS index_counts (
  pod text PRIMARY KEY, received bigint DEFAULT 0, old bigint DEFAULT 0,
  embedded bigint DEFAULT 0, written bigint DEFAULT 0
);

SELECT format('CREATE ROLE %I LOGIN', r) FROM unnest(ARRAY['indexer','search']) r
 WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = r) \gexec
ALTER ROLE indexer PASSWORD :'indexer';
ALTER ROLE search PASSWORD :'search';
GRANT SELECT, INSERT, UPDATE ON listings, policies, index_counts TO indexer;
GRANT SELECT ON listings, policies TO search;
