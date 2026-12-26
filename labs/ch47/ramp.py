"""第47章：新しい版の割合を、少しずつ上げる。悪化したら、すぐに 0% に戻す

    ramp.py <新しい版> [--zero 特徴量,…]
        --zero   取れなかった特徴量を 0 で埋める誤りを、新しい版にだけ入れる
"""
import argparse
import sys
import time
from math import sqrt
from pathlib import Path

import ranker_client as rc
from visitors import visit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "monitoring"))
from ask import ask  # noqa: E402

STAGES, VISITS = (1, 10, 50, 100), 30_000
NAMES = ("visits", "errors", "score_sum", "bought")


def totals():
    """Prometheus にある、版ごとの合計"""
    found = {}
    for name in NAMES:
        for labels, points in ask(f"sum by (version) (ranker_{name}_total)"):
            found[name, labels["version"]] = points[-1][1]
    return found


def settled(sent):
    """送った訪問の数が、Prometheus に届くまで待つ（5 秒ごとに集めている）"""
    while True:
        now = totals()
        if sum(v for (name, _), v in now.items() if name == "visits") >= sent:
            return now
        time.sleep(1)


def slowest(version, seconds):
    """一まとめの処理にかかった時間の、95% 点（ミリ秒）"""
    found = ask(f'histogram_quantile(0.95, sum by (le) (increase(ranker_seconds_bucket{{version="{version}"}}[{seconds}s])))')
    return found[0][1][-1][1] * 1000


def rules(old, new, ms):
    """（名前、守れているか）。切替えを始める前に決めておく"""
    n, m = old["visits"], new["visits"]
    a, b = old["bought"] / n, new["bought"] / m
    noise = 2.58 * sqrt(a * (1 - a) / n + b * (1 - b) / m)    # 99% の幅
    shift = new["score_sum"] / m - old["score_sum"] / n
    return [("失敗", new["errors"] <= 0.001 * m),
            ("遅さ", ms <= 50),
            ("予測", abs(shift) <= 0.05),
            ("購入", b - a + noise >= 0)]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("version")
    p.add_argument("--zero", default="")
    args = p.parse_args()
    champion, zero = rc.rollout()["champion"], [z for z in args.zero.split(",") if z]
    print("割合  新しい版の訪問  失敗  95%の遅さ  予測の平均   買った割合   判定")
    before = totals()
    kept = None                                       # 100% の段では、一つ前の段の古い版と比べる
    for i, percent in enumerate(STAGES):
        rc.set_rollout(challenger=args.version, percent=percent, zero=zero)
        started = time.time()
        visit(VISITS, seed=100 + i, days=1)
        now = settled(sum(v for (name, _), v in before.items() if name == "visits") + VISITS)
        took = int(time.time() - started) + 10
        grew = {v: {n: now.get((n, v), 0) - before.get((n, v), 0) for n in NAMES} for v in (champion, args.version)}
        kept = grew[champion] if grew[champion]["visits"] else kept
        old, new, ms = kept, grew[args.version], slowest(args.version, took)
        broken = [name for name, good in rules(old, new, ms) if not good]
        show = "  ".join("{:.3f}→{:.3f}".format(*(x[n] / x["visits"] for x in (old, new))) for n in ("score_sum", "bought"))
        print(f"{percent:>3}%  {new['visits']:>14,.0f}  {new['errors']:>4.0f}  {ms:>4.0f} ミリ秒  {show}  {'×' + '・'.join(broken) if broken else '次へ'}")
        before = now
        if broken:
            rc.set_rollout(challenger=None, percent=0, zero=[])
            print(f"0% に戻しました。すべての人が、版 {champion} です")
            sys.exit()
    rc.set_rollout(champion=args.version, challenger=None, percent=0, zero=[])
    print(f"切替えが終わりました。すべての人が、版 {args.version} です")
