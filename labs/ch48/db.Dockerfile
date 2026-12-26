# 第48章：PostgreSQL 18 に、ベクトル（pgvector）とグラフ（Apache AGE）を入れる
FROM apache/age:release_PG18_1.8.0 AS age
FROM pgvector/pgvector:1.0.0-pg18
COPY --from=age /usr/share/postgresql/18/extension/age* \
  /usr/share/postgresql/18/extension/
COPY --from=age /usr/lib/postgresql/18/lib/age.so \
  /usr/lib/postgresql/18/lib/
