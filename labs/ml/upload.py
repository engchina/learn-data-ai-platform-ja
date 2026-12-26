"""学習データを、端末から RustFS へ送る

    uv run --python 3.12 --with boto3==1.45.8 labs/ml/upload.py [ファイル…]
"""
import hashlib
import json
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lakehouse"))
import kube  # noqa: E402

here = Path.home() / "shiosai-ml/features"
version = json.loads((here / "training.json").read_text())["definition"]
keys = kube.secret("rustfs-mlops")
with kube.forward("rustfs-svc", 9000) as url:
    s3 = boto3.client("s3", endpoint_url=url, region_name="us-east-1",
                      aws_access_key_id=keys["access"], aws_secret_access_key=keys["secret"])
    for name in sys.argv[1:] or ("training.parquet", "training.json"):
        body = (here / name).read_bytes()
        s3.put_object(Bucket="shiosai-ml", Key=f"features/{version}/{name}", Body=body)
        print(f"features/{version}/{name}  {len(body):,} バイト  {hashlib.sha256(body).hexdigest()[:8]}")
