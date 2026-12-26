"""第18章：古い表と新しい表を、日ごとに照合する。食い違いがあれば、終了コード 1 で終わる

    verify.py [はじめの日] [終わりの日]

件数と合計だけでは、値の入れ替わりに気付けない。行の中身のハッシュを足したものも比べる。
"""
import sys

from pyspark.sql.functions import col, count, sum as total, xxhash64

from lake import new, old, session

first, last = (sys.argv[1:] + ["2026-01-01", "2026-12-31"])[:2] if len(sys.argv) != 2 else (sys.argv[1], sys.argv[1])
spark = session()


def summary(table):
    names = [c for c in new(spark).columns if c != "day"]
    content = xxhash64(*names).cast("decimal(38,0)")
    rows = (table.where(col("day").between(first, last)).groupBy("day")
            .agg(count("*"), total("total_amount"), total(content))
            .collect())
    return {str(r[0]): tuple(r[1:]) for r in rows}


a, b = summary(old(spark)), summary(new(spark))
bad = 0
for day in sorted(a.keys() | b.keys()):
    x, y = a.get(day), b.get(day)
    if x == y:
        continue
    bad += 1
    what = "新しい表にない" if y is None else "古い表にない" if x is None else "、".join(
        f"{n}（古い {p:,}、新しい {q:,}）" if n != "中身" else n for n, p, q in zip(("件数", "合計", "中身"), x, y) if p != q) + "が違う"
    print(f"NG  {day}：{what}")
print(f"{'NG' if bad else 'OK'}  {len(a.keys() | b.keys())} 日を照合、食い違い {bad} 日　"
      f"古い {sum(v[0] for v in a.values()):,} 行 {sum(v[1] for v in a.values()):,} 円、"
      f"新しい {sum(v[0] for v in b.values()):,} 行 {sum(v[1] for v in b.values()):,} 円")
spark.stop()
sys.exit(1 if bad else 0)
