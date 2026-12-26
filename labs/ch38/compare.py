"""第38章：まとめる前（mart）と後（mart_check）の表を、すべての行で比べる

    python3 labs/ch38/compare.py
"""
import subprocess
import sys
from pathlib import Path

LABS = Path(__file__).parents[1]
sys.path.insert(0, str(LABS / "monitoring"))
from ask import table  # noqa: E402

names = sorted(p.stem for p in (LABS / "dataspec/specs").glob("*.yaml"))
sql = " UNION ALL ".join(
    f"SELECT '{n}', (SELECT count(*) FROM mart.{n}), (SELECT count(*) FROM mart_check.{n}), "
    f"(SELECT count(*) FROM (SELECT * FROM mart.{n} EXCEPT ALL SELECT * FROM mart_check.{n}))" for n in names)
out = subprocess.run([LABS / "lakehouse/sql.sh", sql], capture_output=True, text=True, check=True).stdout.splitlines()[1:]
found = sorted(line.split() for line in out)
table([["データセット", "前の行", "後の行", "違う行"], *([n, *(f"{int(x):,}" for x in r)] for n, *r in found)])
sys.exit(any(a != b or int(c) for _, a, b, c in found))
