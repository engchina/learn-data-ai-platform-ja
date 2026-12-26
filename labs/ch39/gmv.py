"""第39章：三つの部署の「流通総額」と、その差の内訳を調べ、正解（answers.json の gmv）と照らす

    python3 labs/ch39/gmv.py
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "labs/monitoring"))
from ask import table  # noqa: E402

right = json.loads((ROOT / "data/out/medium/answers.json").read_text())["gmv"]
gap = right["difference"]
# 部署の表の合計 3 つと、注文の表から数えた差の内訳 3 つを、一度に集める
SQL = """
SELECT (SELECT sum(amount) FROM mart.daily_sales), (SELECT sum(gmv) FROM mart.daily_gmv), (SELECT sum(item_sales) FROM mart.daily_item_sales),
  sum(total_amount) FILTER (WHERE status = 'cancelled'),
  sum(shipping_fee) FILTER (WHERE status <> 'cancelled'),
  sum(tax) FILTER (WHERE status <> 'cancelled')
FROM market.orders"""
out = subprocess.run([ROOT / "labs/lakehouse/sql.sh", SQL], capture_output=True, text=True, check=True).stdout.splitlines()
sales, plan, items, cancelled, shipping, tax = map(int, out[-1].split())
rows = [("営業の「流通総額」", "daily_sales", sales, right["all_total"]),
        ("　－ 取り消された注文", "orders", cancelled, gap["cancelled"]),
        ("経営企画の「流通総額」", "daily_gmv", plan, right["without_cancelled"]),
        ("　－ 送料", "orders", shipping, gap["shipping"]),
        ("　－ 税", "orders", tax, gap["tax"]),
        ("分析の「流通総額」", "daily_item_sales", items, right["items_only"])]
table([["数字", "数えた表", "金額（円）", "正解と"], *([n, t, f"{v:>13,}", "一致" if v == r else "違う"] for n, t, v, r in rows)])
print(f"営業 － 取消し ＝ 経営企画：{sales - cancelled == plan}　経営企画 － 送料 － 税 ＝ 分析：{plan - shipping - tax == items}")
print(f"営業は、分析の {sales / items:.2f} 倍")
sys.exit(any(v != r for *_, v, r in rows))
