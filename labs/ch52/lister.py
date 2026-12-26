"""RustFS に、一覧だけを見られる利用者 cost を作る。中身は読めない。キーは、名前空間 cost の Secret に保存する。--drop で消す"""
import hashlib
import json
import secrets
import subprocess
import sys
from pathlib import Path

from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.credentials import Credentials

sys.path.insert(0, str(Path(__file__).parents[1] / "lakehouse"))
import kube  # noqa: E402

root = kube.secret("rustfs-root")
POLICY = {"Version": "2012-10-17", "Statement": [
    {"Effect": "Allow", "Action": ["s3:ListAllMyBuckets", "s3:ListBucket"], "Resource": ["arn:aws:s3:::*"]}]}


def send(method, path, body=None, allow=()):
    """管理者のキーで署名して送る"""
    data = json.dumps(body).encode() if body else b""
    request = AWSRequest(method, url + "/rustfs/admin/v3/" + path, data=data, headers={"x-amz-content-sha256": hashlib.sha256(data).hexdigest()})
    SigV4Auth(Credentials(root["RUSTFS_ACCESS_KEY"], root["RUSTFS_SECRET_KEY"]), "s3", "us-east-1").add_auth(request)
    return kube.http(method, request.url, data or None, dict(request.headers), allow)


with kube.forward("rustfs-svc", 9000) as url:
    if sys.argv[1:] == ["--drop"]:
        send("DELETE", "remove-user?accessKey=cost", allow=(404,))
        send("DELETE", "remove-canned-policy?name=list-only", allow=(404,))
        print("利用者 cost を消しました")
        sys.exit()
    key = secrets.token_hex(20)
    send("PUT", "add-canned-policy?name=list-only", POLICY)
    send("PUT", "add-user?accessKey=cost", {"secretKey": key, "status": "enabled"})
    send("PUT", "set-user-or-group-policy?policyName=list-only&userOrGroup=cost&isGroup=false")
body = {"apiVersion": "v1", "kind": "Secret", "metadata": {"name": "rustfs-cost", "namespace": "cost"}, "stringData": {"access": "cost", "secret": key}}
subprocess.run(["kubectl", "--context", "kind-shiosai-a", "apply", "-f", "-"], input=json.dumps(body), text=True, check=True, capture_output=True)
print("利用者 cost：バケットの一覧だけを見られます")
