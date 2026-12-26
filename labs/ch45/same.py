"""第45章：Triton の答えを、元の PyTorch の答えと比べる。same.py <モデル>…"""
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ch42"))
import features as f  # noqa: E402

t = pq.read_table(f.OUT / "training.parquet", filters=[("split", "=", "test")]).slice(0, 1000)
x = f.inputs({c: t[c].to_numpy() for c in f.FEATURES})


def triton(model):
    """行列を、バイト列のまま送り、バイト列で受け取る"""
    head = json.dumps({"inputs": [{"name": "x", "shape": list(x.shape), "datatype": "FP32", "parameters": {"binary_data_size": x.nbytes}}],
                       "parameters": {"binary_data_output": True}}).encode()
    request = urllib.request.Request(f"http://localhost:8045/v2/models/{model}/infer", head + x.tobytes(),
                                     {"Content-Type": "application/octet-stream", "Inference-Header-Content-Length": str(len(head))})
    with urllib.request.urlopen(request) as r:
        return np.frombuffer(r.read()[int(r.headers["Inference-Header-Content-Length"]):], dtype="float32")


print("モデル          差（最大）  差（平均）  並び順の変わった商品（1,000 件のうち）")
for model in sys.argv[1:]:
    with torch.inference_mode():
        right = torch.export.load(Path.home() / f"shiosai-ml/serving/{model.split('-')[0]}.pt2").module()(torch.from_numpy(x)).numpy()
    got = triton(model)
    gap, moved = np.abs(got - right), int((np.argsort(-got, kind="stable") != np.argsort(-right, kind="stable")).sum())
    print(f"{model:<14}  {gap.max():.8f}  {gap.mean():.8f}  {moved:>6}")
