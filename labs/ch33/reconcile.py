"""第33章：mart.daily_gmv を、元の CSV から数え直した値と、日ごとに照合する

    python3 labs/ch33/reconcile.py 2026-11-01 2026-11-30
"""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "labs/monitoring"))
from ask import table  # noqa: E402

first, last = sys.argv[1:]


def from_csv():
    """Spark も Iceberg も使わない数え方。{日: (件数, 円)}"""
    days = {}
    for path in sorted((ROOT / "data/out/medium/orders").glob("*.csv")):
        if first <= path.stem <= last:
            with open(path, encoding="utf-8") as f:
                kept = [int(r["total_amount"]) for r in csv.DictReader(f) if r["status"] != "cancelled"]
            days[path.stem] = (len(kept), sum(kept))
    return days


def from_table():
    sql = f"SELECT day, sum(orders), sum(gmv) FROM mart.daily_gmv WHERE day BETWEEN '{first}' AND '{last}' GROUP BY day"
    out = subprocess.run([str(ROOT / "labs/lakehouse/sql.sh"), sql], capture_output=True, text=True, check=True).stdout
    return {d: (int(n), int(yen)) for d, n, yen in (line.split() for line in out.splitlines()[1:])}


source, made = from_csv(), from_table()
rows = [["", "日数", "件数", "流通総額（円）"]]
for name, days in (("元の CSV", source), ("mart.daily_gmv", made)):
    rows.append([name, str(len(days)), *(f"{sum(x):,}" for x in list(zip(*days.values())) or [(), ()])])
table(rows)
wrong = [d for d in source if made.get(d) != source[d]]
print(f"件数か金額の合わない日：{len(wrong)}")
sys.exit(bool(wrong))
