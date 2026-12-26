"""同じモデルを、特徴量の表だけを変えて学習し、評価の点と、本当に使うときの点を比べる"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "4")

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.metrics import log_loss, roc_auc_score  # noqa: E402

import features as f  # noqa: E402

STATIC = ("price", "price_ratio", "photos", "listed_days", "seller_listings")


def load(name, split):
    return duckdb.sql(f"""FROM '{f.OUT}/{name}.parquet' WHERE split = '{split}'
                          ORDER BY as_of, listing_id""").fetchnumpy()


def fit(train, numbers=f.NUMBERS):
    return HistGradientBoostingClassifier(random_state=0).fit(f.inputs(train, numbers), train[f.TARGET])


def score(model, rows, numbers):
    p, y = model.predict_proba(f.inputs(rows, numbers))[:, 1], rows[f.TARGET]
    top = np.argsort(-p, kind="stable")[:len(p) // 10]
    return "  ".join(f"{v:.3f}" for v in (roc_auc_score(y, p), log_loss(y, p), y[top].mean()))


if __name__ == "__main__":
    train, test = load("naive", "train"), load("naive", "test")
    print(f"学習 {len(train[f.TARGET]):,} 行、評価 {len(test[f.TARGET]):,} 行")
    print(f"{'':24}評価の表                本当の使い方\n{'':24}AUC    損失   上位1割   AUC    損失   上位1割")
    for title, extra in (("販売数を使わない        ", ()),
                         ("出品者の販売数（誤り）  ", ("seller_sold",)),
                         ("出品の販売数（誤り）    ", ("listing_sold",)),
                         ("時点を守った販売数      ", ("listing_sold_7d", "listing_sold_28d", "seller_sold_28d"))):
        names = STATIC + extra
        model = fit(train, names)
        then = tuple(n + "_then" if n in ("seller_sold", "listing_sold") else n for n in names)
        print(f"{title}{score(model, test, names)}     {score(model, test, then)}")
    y, base = test[f.TARGET], train[f.TARGET].mean()
    print(f"\n全部に同じ確率 {base:.3f} を付けたとき：AUC 0.500、損失 {log_loss(y, np.full(len(y), base)):.3f}、上位1割 {y.mean():.3f}")
