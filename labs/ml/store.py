"""学習データの置き場所（RustFS のバケット shiosai-ml）と、モデルに渡す形"""
import hashlib
import os
from pathlib import Path

import pyarrow.fs
import pyarrow.parquet as pq
import torch

import features as f

BUCKET = "shiosai-ml"
PROGRAMS = sorted(Path(__file__).parent.glob("*.py"))
CODE = hashlib.sha256(                               # プログラムの版
    b"".join(p.read_bytes() for p in PROGRAMS)).hexdigest()[:12]
FOLDER = f"{BUCKET}/features/{f.VERSION}"            # 特徴量の定義の版ごとに分ける


def files():
    return pyarrow.fs.S3FileSystem(
        access_key=os.environ["S3_ACCESS"], secret_key=os.environ["S3_SECRET"], region="us-east-1",
        endpoint_override=os.environ.get("S3_ENDPOINT", "http://rustfs-svc.lakehouse:9000"))


def load(split, name="training"):
    """行列と答え。行の順は、いつも同じ"""
    t = pq.read_table(f"{FOLDER}/{name}.parquet", filesystem=files(), filters=[("split", "=", split)])
    t = t.sort_by([("as_of", "ascending"), ("listing_id", "ascending")])
    columns = {c: t[c].to_numpy() for c in (*f.FEATURES, f.TARGET)}
    return torch.from_numpy(f.inputs(columns)), torch.from_numpy(columns[f.TARGET].astype("float32"))
