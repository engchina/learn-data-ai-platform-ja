"""第37章：mart の合計を、元の CSV から数えた正解（answers.json）と照らす

    python3 labs/ch37/answers.py [名前空間]
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "labs/monitoring"))
from ask import table  # noqa: E402

space = (sys.argv[1:] or ["mart"])[0]
right = json.loads((ROOT / "data/out/medium/answers.json").read_text())["gmv"]
# データセット：(金額の列, 正解の項目)
MADE = {"daily_sales": ("amount", "all_total"), "keiri_sales_by_day": ("sales", "all_total"),
        "daily_gmv": ("gmv", "without_cancelled"), "finance_report": ("gmv", "without_cancelled"),
        "shop_revenue": ("revenue", "items_only"),
        **{n: ("item_sales", "items_only") for n in ("category_daily_sales", "category_monthly_sales", "daily_item_sales", "seller_daily_sales", "seller_monthly_sales", "top_sellers")}}
sql = " UNION ALL ".join(f"SELECT '{n}', count(*), sum({c}) FROM {space}.{n}" for n, (c, _) in MADE.items())
out = subprocess.run([ROOT / "labs/lakehouse/sql.sh", sql], capture_output=True, text=True, check=True).stdout.splitlines()[1:]
found = {n: (int(rows), int(total)) for n, rows, total in map(str.split, out)}
table([["データセット", "行", "合計（円）", "正解と"], *([n, f"{found[n][0]:,}", f"{found[n][1]:,}", "一致" if found[n][1] == right[a] else "違う"] for n, (_, a) in MADE.items())])
sys.exit(any(found[n][1] != right[a] for n, (_, a) in MADE.items()))
