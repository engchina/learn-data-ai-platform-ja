"""第55章：売出しの間の値を、約束と比べる。score.py <さかのぼる秒数>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "monitoring"))
from ask import ask, table  # noqa: E402

w = f"{sys.argv[1]}s"


def one(query):
    found = ask(query)
    return found[0][1][-1][1] if found else float("nan")


orders = one(f"sum(increase(shiosai_orders_total[{w}]))")
fresh = min(1, one(f'sum(increase(shiosai_order_visible_seconds_bucket{{le="5.0"}}[{w}]))') / orders)      # 全部の数は、入口で数える
p99 = one(f"histogram_quantile(0.99, sum by (le) (increase(shiosai_order_visible_seconds_bucket[{w}])))")
drift = one("max(abs(shiosai_gmv_drift))")
wrong = one(f'sum(increase(shiosai_gmv_checks_total{{result="ng"}}[{w}])) or vector(0)') / one(f"sum(increase(shiosai_gmv_checks_total[{w}]))")
rows = [["見ること", "約束", "測った値", ""]]
for name, goal, value, good in [
        ("5 秒以内に画面に入った割合", "99% 以上", f"{fresh:.2%}", fresh >= .99),
        ("金額の合った照合の割合", "99.9% 以上", f"{1 - wrong:.2%}", wrong <= .001),
        ("落ち着いた後の、金額のずれ", "0 円", f"{drift:,.0f} 円", drift == 0)]:
    rows.append([name, goal, value, "OK" if good else "NG"])
table(rows)
print(f"受け付けた注文 {orders:,.0f} 件、画面に入るまでの 99% は {p99:.1f} 秒")
