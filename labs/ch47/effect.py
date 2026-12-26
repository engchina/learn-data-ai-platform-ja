"""第47章：価格の変化が、予測にどう響いたか。ranker の Pod の中で動かす"""
from datetime import date

import mlflow
import numpy as np
import pyarrow.parquet as pq
import torch

import features as f
import store

t = pq.read_table(f"{store.FOLDER}/training.parquet", filesystem=store.files(), filters=[("split", "=", "test")])
rows = {c: t[c].to_numpy() for c in ("as_of", "listed_days", *f.FEATURES, f.TARGET)}
with torch.no_grad():
    p = mlflow.pytorch.load_model("models:/sold-next-7d/2")(torch.from_numpy(f.inputs(rows))).numpy()
fresh = rows["listed_days"] <= 7
print("予測の時点  出品          行  価格の比  予測の平均  本当に売れた割合")
for day in (date(2026, 11, 10), date(2026, 11, 17)):
    for label, who in (("7 日以内", fresh), ("それより前", ~fresh)):
        mine = who & (rows["as_of"] == np.datetime64(day))
        print(f"{day}  {label:<{12 - len(label)}}{mine.sum():>8,}  {rows['price_ratio'][mine].mean():>8.2f}  {p[mine].mean():>10.3f}  {rows[f.TARGET][mine].mean():>16.3f}")
