"""RustFS のバケット shiosai-ml の中身を消す（各章の reset.sh から動かす）。引数で、消す場所を選べる"""
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lakehouse"))
import kube  # noqa: E402

if keys := kube.secret("rustfs-mlops"):
    with kube.forward("rustfs-svc", 9000) as url:
        s3 = boto3.client("s3", endpoint_url=url, region_name="us-east-1", aws_access_key_id=keys["access"], aws_secret_access_key=keys["secret"])
        count = 0
        for prefix in sys.argv[1:] or [""]:
            for page in s3.get_paginator("list_objects_v2").paginate(Bucket="shiosai-ml", Prefix=prefix):
                for item in page.get("Contents", []):
                    s3.delete_object(Bucket="shiosai-ml", Key=item["Key"])
                    count += 1
    print(f"バケット shiosai-ml から {count} 個のファイルを消しました")
