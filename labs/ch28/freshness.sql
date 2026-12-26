WITH e AS (SELECT data_file.file_path AS f, snapshot_id
           FROM market.@TABLE@.entries WHERE status = 1),
     t AS (SELECT s.committed_at, o.kafka_time
           FROM (SELECT *, _file AS f FROM market.@TABLE@) o
           JOIN e USING (f)
           JOIN market.@TABLE@.snapshots s USING (snapshot_id)),
     lag AS (SELECT unix_millis(committed_at)
             - unix_millis(kafka_time) AS ms FROM t)
SELECT count(*) AS rows,
       round(percentile_approx(ms, 0.5) / 1000, 1) AS half_sec,
       round(max(ms) / 1000, 1) AS max_sec,
       (SELECT count(*) FROM market.@TABLE@.files) AS files,
       (SELECT round(avg(file_size_in_bytes) / 1024)
        FROM market.@TABLE@.files) AS avg_kb,
       (SELECT count(*) FROM market.@TABLE@.snapshots) AS commits
FROM lag
