"""第47章：実験の道具

    groups          割り当ての、割合・安定性・Pod の間の一致・ほかの実験との重なりを見る
    aa <記録>       同じモデルを見せた記録を 1,000 回分けて、ないはずの差を「ある」と言う割合を数える
    plan <記録>     要る人数を計算する
    judge <記録> <古い版> <新しい版>    二つの版を比べ、決めておいた基準に当てる
"""
import sys
from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

import ranker_client as rc

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))
import split  # noqa: E402

USERS = range(1, 100_001)
Z95 = 1.96


def read(name):
    t = pq.read_table(Path.home() / f"shiosai-ml/experiment/{name}.parquet")
    return {c: t[c].to_numpy(zero_copy_only=False) for c in t.column_names}


def p_value(z):
    return erfc(abs(z) / sqrt(2))


def difference(bought_a, n_a, bought_b, n_b):
    """割合の差と、その標準誤差。どちらも B − A"""
    a, b = bought_a / n_a, bought_b / n_b
    return b - a, np.sqrt(a * (1 - a) / n_a + b * (1 - b) / n_b)


def buyers(rows, last_day=99):
    """利用者ごとに、一度でも買ったか"""
    use = rows["day"] <= last_day
    came, bought = np.zeros(len(USERS) + 1, bool), np.zeros(len(USERS) + 1, bool)
    came[rows["user_id"][use]] = True
    bought[rows["user_id"][use & rows["bought"]]] = True
    return came, bought


def groups():
    salt = rc.rollout()["salt"]
    b = np.array([split.bucket(salt, u) for u in USERS])
    print("新しい版の割合の設定   1%：{:.2%}　10%：{:.2%}　50%：{:.2%}".format(*((b < p * 100).mean() for p in (1, 10, 50))))
    print(f"10% で新しい版だった人のうち、50% にしても新しい版の人：{(b[b < 1000] < 5000).mean():.0%}")
    other = np.array([split.bucket("search-1", u) for u in USERS]) < 5000
    print(f"別の実験 search-1 の B の割合   この実験の A の中：{other[b >= 5000].mean():.1%}　B の中：{other[b < 5000].mean():.1%}")
    rc.set_rollout(challenger="2", percent=50)
    with rc.connect() as calls:
        answers = {call("/groups?first=1&last=5000") for call in calls}
        mine = "".join(str(int(split.is_new(salt, u, 50))) for u in range(1, 5001))
        print(f"Pod {len(calls)} つと、この端末の計算の、5,000 人の割り当ての種類：{len(answers | {mine})}")
    rc.set_rollout(challenger=None, percent=0)


def aa(name, times=1000):
    rows, r = read(name), np.random.default_rng(0)
    days = sorted(set(rows["day"].tolist()))
    daily = [buyers(rows, d) for d in days]
    visits = np.bincount(rows["user_id"], minlength=len(USERS) + 1)
    sold = np.bincount(rows["user_id"], rows["bought"], minlength=len(USERS) + 1)
    wrong = {"利用者ごとに数え、最後に一度だけ見る": 0, "訪問ごとに数え、最後に一度だけ見る": 0, "利用者ごとに数え、毎日見て、差が出たら終える": 0}
    for _ in range(times):
        new = r.random(len(USERS) + 1) < 0.5
        z = []
        for came, bought in daily:
            d, se = difference(bought[~new].sum(), came[~new].sum(), bought[new].sum(), came[new].sum())
            z.append(abs(d / se))
        d, se = difference(sold[~new].sum(), visits[~new].sum(), sold[new].sum(), visits[new].sum())
        for k, hit in zip(wrong, (z[-1] > Z95, abs(d / se) > Z95, max(z) > Z95)):
            wrong[k] += hit
    print(f"同じモデルを {len(days)} 日見せた記録を、{times:,} 回、でたらめに二つに分けた")
    for k, n in wrong.items():
        print(f"  {n / times:>6.1%}  {k}")


def plan(name):
    came, bought = buyers(read(name))
    p = bought.sum() / came.sum()
    print(f"いまの版で、買った人の割合：{p:.2%}（{came.sum():,} 人のうち {bought.sum():,} 人）")
    print("見つけたい差（比）  1 組に要る人数")
    for lift in (0.02, 0.05, 0.10):
        n = (Z95 + 0.84) ** 2 * 2 * p * (1 - p) / (p * lift) ** 2     # 本当に差があるとき、80% の割合で見つける
        print(f"{lift:>17.0%}  {n:>14,.0f}")


def judge(name, old, new):
    rows = read(name)
    version = np.full(len(USERS) + 1, "", object)
    version[rows["user_id"]] = rows["version"]
    came, bought = buyers(rows)
    n = {v: int((came & (version == v)).sum()) for v in (old, new)}
    x = {v: int((bought & (version == v)).sum()) for v in (old, new)}
    print("版  来た人   買った人  割合")
    for v in (old, new):
        print(f"{v:>2}  {n[v]:>7,}  {x[v]:>7,}  {x[v] / n[v]:.2%}")
    skew = p_value((n[new] - n[old]) / sqrt(n[new] + n[old]))
    d, se = difference(x[old], n[old], x[new], n[new])
    low, high, base = d - Z95 * se, d + Z95 * se, x[old] / n[old]
    print(f"差 {d * 100:+.2f} ポイント（95% 信頼区間 {low * 100:+.2f} 〜 {high * 100:+.2f}）、比で {d / base:+.1%}（{low / base:+.1%} 〜 {high / base:+.1%}）")
    checks = {f"割り当てが 50% からずれていない（p = {skew:.2f}、0.001 以上）": skew >= 0.001,
              "信頼区間の下の端が 0 より大きい": low > 0}
    for k, good in checks.items():
        print(f"{'OK' if good else 'NG'}  {k}")
    print("判断：" + ("新しい版に切り替える" if all(checks.values()) else "切り替えない"))


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
