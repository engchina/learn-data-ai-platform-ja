"""第37章：手で書いた 6 本（mart）と、仕様から作ったもの（mart_check）を、11 月の一行ずつ比べる

    python3 labs/ch37/compare.py
"""
import subprocess
import sys
from pathlib import Path

LABS = Path(__file__).parents[1]
sys.path.insert(0, str(LABS / "monitoring"))
from ask import table  # noqa: E402

JOBS = {"category_daily_sales": "day", "daily_gmv": "day", "daily_sales": "day",
        "finance_report": "month", "keiri_sales_by_day": "sales_date", "seller_daily_sales": "day"}


def november(space, name):
    return f"SELECT * FROM {space}.{name} WHERE {JOBS[name]} BETWEEN '2026-11-01' AND '2026-11-30'"


sql = " UNION ALL ".join(
    f"SELECT '{n}', (SELECT count(*) FROM ({november('mart', n)})), (SELECT count(*) FROM ({november('mart_check', n)})), "
    f"(SELECT count(*) FROM ({november('mart', n)} EXCEPT ALL {november('mart_check', n)})), "
    f"(SELECT count(*) FROM ({november('mart_check', n)} EXCEPT ALL {november('mart', n)}))" for n in JOBS)
out = subprocess.run([LABS / "lakehouse/sql.sh", sql], capture_output=True, text=True, check=True).stdout.splitlines()[1:]
found = sorted(line.split() for line in out)
table([["データセット", "手で書いた行", "仕様からの行", "手だけにある行", "仕様だけにある行"],
       *([n, *(f"{int(x):,}" for x in r)] for n, *r in found)])
print("合わないデータセット：" + ("、".join(n for n, _, _, a, b in found if (a, b) != ("0", "0")) or "なし"))
