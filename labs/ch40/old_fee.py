"""第40章：検査に合格してしまう、誤ったファイルを作る。900 円の送料が、古い 700 円のまま

    python3 labs/ch40/old_fee.py
"""
import csv
from pathlib import Path

OUT = Path(__file__).parents[2] / "data/out"
name = "orders/2026-10-14.csv"
changed = 0
(OUT / "ch40").mkdir(exist_ok=True)
with open(OUT / "medium" / name) as good, open(OUT / "ch40/old-fee.csv", "w", newline="") as bad:
    rows = csv.DictReader(good)
    out = csv.DictWriter(bad, rows.fieldnames, lineterminator="\n")
    out.writeheader()
    for row in rows:
        if row["shipping_fee"] == "900":
            row["shipping_fee"] = "700"
            row["total_amount"] = int(row["total_amount"]) - 200      # 合計も、700 円で計算してある
            changed += 1
        out.writerow(row)
print(f"data/out/ch40/old-fee.csv：{changed:,} 件の送料が 200 円少ない（合わせて {changed * 200:,} 円）")
