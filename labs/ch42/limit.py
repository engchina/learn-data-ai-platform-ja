"""演習データを作った確率から、どんなモデルでも超えられない点の目安を求める（本物のデータでは分からない）"""
import sys
from bisect import bisect_right

import numpy as np
from sklearn.metrics import log_loss, roc_auc_score

import features as f
from compare import load

sys.path.insert(0, str(f.HERE.parents[1] / "data"))
import generate as g  # noqa: E402

*_, picks = g.masters("medium")                      # 店の組ごとの、出品の番号・重みの累計・出品した日
shares = (*g.HOT_SHARE, 1 - sum(g.HOT_SHARE))
orders = [n for n, _ in g.orders_per_day(g.SCALES["medium"][0])]
test = load("training", "test")
first_day = (test["as_of"].astype("datetime64[D]") - np.datetime64(g.START)).astype(int)
p = np.zeros(len(first_day))
for start in np.unique(first_day):
    expected = np.zeros(60_001)                      # 7 日の間に、出品ごとに売れる数の見込み
    for (ids, cumulative, listed), share in zip(picks, shares):
        weight = np.diff(cumulative, prepend=0)
        for day in range(start, start + 7):
            k = bisect_right(listed, day - 1)        # その日より前に出品されたもの
            expected[np.array(ids[:k]) + 1] += orders[day] * share * (1 - g.CANCEL) * weight[:k] / cumulative[k - 1]
    rows = first_day == start
    p[rows] = 1 - np.exp(-expected[test["listing_id"][rows]])
y = test[f.TARGET]
print(f"データを作った確率で予測したとき：AUC {roc_auc_score(y, p):.3f}、損失 {log_loss(y, p):.3f}")
