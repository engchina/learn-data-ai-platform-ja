"""監査の記録を、SQL（DuckDB）で調べる

    python /app/report.py "SELECT …"

    queries  一つの問い合わせが一行。ts（日本の時刻）、query_id、who、error、refused（断った操作と表）、row_count
    lost     OPA の判断はあるのに、Trino からの記録がない問い合わせ。query_id、who
    reads    読んだ列が一行。ts、query_id、who、purpose（名乗った目的）、column_name、class（分類）、shown（隠さずに見せたか）
"""
import json
import sys
import unicodedata
from pathlib import Path

import duckdb

db = duckdb.connect()
db.sql("""CREATE VIEW log AS SELECT * FROM read_json('/audit/*.jsonl', format = 'newline_delimited', columns = {
  ts: 'TIMESTAMP', kind: 'VARCHAR', query_id: 'VARCHAR', who: 'VARCHAR', error: 'VARCHAR', refused: 'VARCHAR',
  row_count: 'BIGINT', read_columns: 'VARCHAR[]', purpose: 'VARCHAR', hidden: 'VARCHAR[]'})""")
db.sql("CREATE VIEW queries AS SELECT ts, query_id, who, error, refused, row_count, read_columns FROM log WHERE kind = 'query'")
db.sql("CREATE TABLE classes (column_name VARCHAR, class VARCHAR)")
classes = json.loads(Path("/policy/columns.json").read_text())["columns"]
db.executemany("INSERT INTO classes VALUES (?, ?)", [(f"{t}.{c}", k) for t, cs in classes.items() for c, k in cs.items()])
# 判断の記録が届いていない問い合わせは、shown が NULL になる
db.sql("""CREATE VIEW reads AS
WITH d AS (SELECT query_id, any_value(purpose) AS purpose, flatten(list(hidden)) AS hidden FROM log WHERE kind = 'decision' GROUP BY query_id),
     r AS (SELECT ts, query_id, who, unnest(read_columns) AS column_name FROM queries WHERE error IS NULL)
SELECT ts, query_id, who, purpose, column_name, coalesce(class, '未分類') AS class, NOT list_contains(hidden, column_name) AS shown
FROM r LEFT JOIN d USING (query_id) LEFT JOIN classes USING (column_name) WHERE column_name NOT LIKE 'information_schema.%'""")
db.sql("CREATE VIEW lost AS SELECT DISTINCT query_id, who FROM log WHERE kind = 'decision' AND query_id NOT IN (SELECT query_id FROM queries)")
found = db.sql(sys.argv[1])
rows = [found.columns, *([("" if v is None else str(v)) for v in r] for r in found.fetchall())]
width = lambda s: sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)
sizes = [max(width(r[i]) for r in rows) for i in range(len(rows[0]))]
for r in rows:
    print("  ".join(c + " " * (n - width(c)) for c, n in zip(r, sizes)).rstrip())
