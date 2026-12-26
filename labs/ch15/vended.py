"""第15章：Polaris が渡す一時的なキーで、RustFS に何ができるかを試す（キーの値は表示しない）

    uv run --with boto3 labs/ch15/vended.py
"""
import json
import sys
import time
import urllib.parse
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

sys.path.insert(0, str(Path(__file__).parent.parent / "lakehouse"))
import kube  # noqa: E402


def attempt(label, action):
    try:
        action()
        print(f"  {label}：できる")
    except ClientError as error:
        print(f"  {label}：断られる（{error.response['Error']['Code']}）")


with kube.forward("polaris", 8181) as catalog, kube.forward("rustfs-svc", 9000) as storage:
    for user in ("spark", "viewer"):
        client, secret = kube.secret(f"polaris-{user}")["credential"].split(":")
        form = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": client,
                                       "client_secret": secret, "scope": "PRINCIPAL_ROLE:ALL"}).encode()
        token = json.loads(kube.http("POST", f"{catalog}/api/catalog/v1/oauth/tokens", form)[1])["access_token"]
        table = json.loads(kube.http("GET", f"{catalog}/api/catalog/v1/shiosai/namespaces/market/tables/listings", headers={
            "Authorization": "Bearer " + token, "X-Iceberg-Access-Delegation": "vended-credentials"})[1])
        c = table["config"]
        minutes = (int(c["s3.session-token-expires-at-ms"]) / 1000 - time.time()) / 60
        print(f"{user} が market.listings を開いたときのキー（あと {minutes:.0f} 分使える）")
        s3 = boto3.client("s3", endpoint_url=storage, region_name="us-east-1", aws_access_key_id=c["s3.access-key-id"],
                          aws_secret_access_key=c["s3.secret-access-key"], aws_session_token=c["s3.session-token"],
                          config=Config(s3={"addressing_style": "path"}))
        here = table["metadata"]["location"].split("/", 3)[3]
        bucket = "shiosai-lake"
        attempt("この表のファイルを読む", lambda: s3.get_object(Bucket=bucket, Key=table["metadata-location"].split("/", 3)[3]))
        attempt("この表の場所に書く", lambda: s3.put_object(Bucket=bucket, Key=here + "/try.txt", Body=b"try"))
        attempt("ほかの表の場所に書く", lambda: s3.put_object(Bucket=bucket, Key="warehouse/internal/try.txt", Body=b"try"))
        attempt("ほかの表のファイルを一覧する", lambda: s3.list_objects_v2(Bucket=bucket, Prefix="warehouse/internal/users/"))
        if user == "spark":
            s3.delete_object(Bucket=bucket, Key=here + "/try.txt")
