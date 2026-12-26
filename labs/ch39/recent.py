"""第39章：同じ指標の定義を、注文のイベント（Kafka）と、日次の表（Iceberg）の両方で計算して比べる

    labs/kafka/run.sh labs/ch39/events.py | labs/metrics/py.sh labs/ch39/recent.py <日>
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb
from dataspec import metric, model

LABS = Path(__file__).parents[1]
sys.path.insert(0, str(LABS / "monitoring"))
from ask import table  # noqa: E402

# イベントを、注文ごとの今の状態に直す
# 同じイベントが二度届いても、順番が前後しても、結果は変わらない
ORDERS = """
CREATE OR REPLACE TABLE orders AS
SELECT order_id, min(event_time)::DATE AS day,
  max_by(type, list_position(['placed', 'paid', 'cancelled'], type))
    AS status,
  any_value(COLUMNS(* EXCLUDE (order_id, event_id, type, event_time)))
FROM events WHERE event_time < $until GROUP BY order_id"""

day = sys.argv[1]
specs, _ = model.load()
tables, _ = model.shapes(specs)
metrics, _ = metric.load()
db = duckdb.connect()
with tempfile.NamedTemporaryFile("wb", suffix=".jsonl") as f:
    f.write(sys.stdin.buffer.read())
    f.flush()
    db.execute(f"""CREATE TABLE events AS SELECT * REPLACE ((event_time::TIMESTAMPTZ AT TIME ZONE 'Asia/Tokyo') AS event_time)
                   FROM read_json('{f.name}')""")

print("イベントに使う SQL（流通総額）\n" + metric.sql_source(metrics["gmv"], [], tables) + "\n")
rows = [["イベントの時刻", "届いた件数", *(f"{m.label}（円）" for m in metrics.values())]]
for hour in (6, 12, 18, 24):
    until = db.execute(f"SELECT DATE '{day}' + INTERVAL {hour} HOUR").fetchone()[0]
    db.execute(ORDERS, {"until": until})
    recent = [db.execute(metric.duckdb(metric.sql_source(m, [], tables)), {"first": day, "last": day}).fetchone()[0] for m in metrics.values()]
    count = db.execute("SELECT count(*) FROM events WHERE event_time < $1", [until]).fetchone()[0]
    rows.append([f"{hour} 時まで", f"{count:,}", *(f"{v:,}" for v in recent)])

# 日次の表の側。同じ定義から作った SQL を、Spark で動かす
batch = " UNION ALL ".join(f"SELECT {i}, value FROM ({metric.sql_from(m, [], specs, tables)[1]})" for i, m in enumerate(metrics.values()))
batch = batch.replace(":first", f"DATE '{day}'").replace(":last", f"DATE '{day}'")
out = subprocess.run([LABS / "lakehouse/sql.sh", batch], capture_output=True, text=True, check=True).stdout.splitlines()[1:]
daily = [int(line.split()[1]) for line in sorted(out)]
rows += [["日次の表", "-", *(f"{v:,}" for v in daily)], ["差", "-", *(f"{a - b:,}" for a, b in zip(recent, daily))]]
table(rows)
twice = db.execute("SELECT count(*) - count(DISTINCT event_id) FROM events").fetchone()[0]
raw = db.execute("SELECT sum(total_amount) FROM events WHERE type = 'placed'").fetchone()[0]
print(f"二度届いたイベント：{twice} 件。注文のイベントを、そのまま足した場合：{raw:,} 円")
sys.exit(recent != [int(v) for v in daily])
