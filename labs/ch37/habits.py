"""第37章：手で書いた SQL を、もう一度流したときと、前の月を流したときに、11 月の値が変わらないかを見る

    python3 labs/ch37/habits.py
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
LABS = HERE.parent
sys.path.insert(0, str(LABS / "monitoring"))
from ask import table  # noqa: E402

# 仕事：(日付の列, 金額の列)
JOBS = {"category_daily_sales": ("day", "item_sales"), "daily_sales": ("day", "amount"), "finance_report": ("month", "gmv"),
        "keiri_sales_by_day": ("sales_date", "sales"), "seller_daily_sales": ("day", "item_sales")}

rows = [["11 月の合計（円）", "1 回流す", "もう一度流す", "10 月を流す"]]
for name, (day, amount) in JOBS.items():
    text = (HERE / f"hand/{name}.sql").read_text()
    look = f"SELECT 'now', coalesce(sum({amount}), 0) FROM mart.{name} WHERE {day} >= '2026-11-01';\n"
    # 10 月の分は、担当がするように、日付だけを書き換えて流す
    october = text.replace("2026-11-01", "2026-10-01").replace("2026-11-30", "2026-10-31").replace("2026-12-01", "2026-11-01")
    script = f"DROP TABLE IF EXISTS mart.{name};\n" + text + look + text + look + october + look
    out = subprocess.run([LABS / "lakehouse/sql.sh", script], capture_output=True, text=True, check=True).stdout
    rows.append([name, *(f"{int(line.split()[1]):,}" for line in out.splitlines() if re.match(r"now +\d", line))])
table(rows)
