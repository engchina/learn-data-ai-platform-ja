"""RustFS に、バケットと、そのバケットだけを使える利用者を作る。何度動かしても同じ結果になる。

    uv run --with botocore labs/lakehouse/storage.py <バケット> <利用者>

利用者のキーは、Secret の rustfs-<利用者> に保存する。
"""
import hashlib
import json
import secrets
import sys

from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.credentials import Credentials

import kube

bucket, user = sys.argv[1:]
root = kube.secret("rustfs-root")


def call(method, path, body=None, allow=()):
    """管理者のキーで署名して送る（S3 と同じ、SigV4 の署名）"""
    data = json.dumps(body).encode() if body else b""
    request = AWSRequest(method, url + path, data=data, headers={"x-amz-content-sha256": hashlib.sha256(data).hexdigest()})
    SigV4Auth(Credentials(root["RUSTFS_ACCESS_KEY"], root["RUSTFS_SECRET_KEY"]), "s3", "us-east-1").add_auth(request)
    return kube.http(method, request.url, data or None, dict(request.headers), allow)


with kube.forward("rustfs-svc", 9000) as url:
    if call("HEAD", f"/{bucket}", allow=(404,))[0] == 404:
        call("PUT", f"/{bucket}")
    print(f"バケット {bucket}：あります")
    policy = {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["s3:*"], "Resource": [f"arn:aws:s3:::{bucket}", f"arn:aws:s3:::{bucket}/*"]},
        {"Effect": "Allow", "Action": ["sts:AssumeRole"]}]}
    call("PUT", f"/rustfs/admin/v3/add-canned-policy?name={bucket}", policy)
    keys = kube.secret(f"rustfs-{user}") or {"access": user, "secret": secrets.token_hex(20)}
    call("PUT", f"/rustfs/admin/v3/add-user?accessKey={user}", {"secretKey": keys["secret"], "status": "enabled"})
    call("PUT", f"/rustfs/admin/v3/set-user-or-group-policy?policyName={bucket}&userOrGroup={user}&isGroup=false")
    kube.save_secret(f"rustfs-{user}", **keys)
    print(f"利用者 {user}：{bucket} だけを使えます。キーは Secret の rustfs-{user}")
