"""第47章：毎日の新しい出品を、9 月の出品と比べ、分布のずれ（PSI）を数える。結果は RustFS に置く"""
import json
import sys
from datetime import date
from pathlib import Path

import boto3
import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "labs/lakehouse"))
import kube  # noqa: E402

LIMIT = 0.2                                          # これを超えたら知らせる
con = duckdb.connect()
con.execute(f"CREATE TABLE new AS FROM read_csv('{ROOT}/data/out/medium/listings.csv') WHERE listed_on >= '2026-09-01'")
rows = con.execute("""
    SELECT listed_on, category, photos, price, price / usual AS price_ratio FROM new
    JOIN (SELECT category, median(price) AS usual FROM new WHERE listed_on < '2026-10-01' GROUP BY 1) USING (category)
    ORDER BY listed_on, listing_id""").fetchnumpy()
day = rows["listed_on"].astype("datetime64[D]")
base = day < np.datetime64("2026-10-01")             # 比べる元：学習に使った期間の初めの 1 か月


def groups(name):
    """値を、9 月の出品がほぼ同じ数ずつ入る、10 までの組に分ける。カテゴリーは、そのまま"""
    x = rows[name]
    if name == "category":
        return np.unique(x, return_inverse=True)[1]
    return np.searchsorted(np.unique(np.quantile(x[base], np.linspace(0, 1, 11)[1:-1])), x, side="left")


def psi(old, new, size):
    """組ごとの割合の差を、割合の比の対数で重く見て、足す"""
    a, b = (np.bincount(g, minlength=size) + 0.5 for g in (old, new))
    a, b = a / a.sum(), b / b.sum()
    return float(((b - a) * np.log(b / a)).sum())


LABEL = {"price_ratio": "価格の比", "price": "価格", "photos": "写真の枚数", "category": "カテゴリー"}
found = []
for name, label in LABEL.items():
    g = groups(name)
    for d in np.unique(day[~base]):
        found.append({"day": f"{d}T00:00:00+09:00", "feature": label, "psi": round(psi(g[base], g[day == d], g.max() + 1), 4)})
found.sort(key=lambda r: r["day"])                    # 画面は、時刻の順に並んだ行を読む
usual = [{"day": f"{d}T00:00:00+09:00", "ratio": round(float(np.median(rows["price_ratio"][day == d])), 3), "listings": int((day == d).sum())}
         for d in np.unique(day)]
keys = kube.secret("rustfs-mlops")
with kube.forward("rustfs-svc", 9000) as url:
    s3 = boto3.client("s3", endpoint_url=url, region_name="us-east-1", aws_access_key_id=keys["access"], aws_secret_access_key=keys["secret"])
    s3.put_object(Bucket="shiosai-ml", Key="monitor/drift.json", Body=json.dumps({"psi": found, "usual": usual}, ensure_ascii=False).encode())

show = [f"2026-11-{d:02}" for d in range(8, 13)]
print("PSI         10月の最大  " + "  ".join(d[5:] for d in show))
for label in LABEL.values():
    mine = {r["day"][:10]: r["psi"] for r in found if r["feature"] == label}
    name = label + "　" * (5 - len(label))
    print(f"{name}  {max(v for d, v in mine.items() if d < '2026-11'):>10.3f}  " + "  ".join(f"{mine[d]:>5.2f}" for d in show))
first = min((r["day"][:10] for r in found if r["psi"] > LIMIT), default="なし")
print(f"{LIMIT} を初めて超えた日：{first}")
