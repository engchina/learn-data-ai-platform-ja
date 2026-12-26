"""第22章：トピックの中身が、ブローカーと RustFS のどちらに、どれだけあるかを表示する

    uv run --with botocore labs/ch22/where.py <トピック>
    uv run --with botocore labs/ch22/where.py --bucket      バケットに残っているファイルの数だけ
"""
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree

from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.credentials import Credentials

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "labs/lakehouse"))
import kube  # noqa: E402

topic = sys.argv[1]


def run(*args):
    return subprocess.run([str(ROOT / "labs/kafka/run.sh"), *args], capture_output=True, text=True, check=True).stdout


def offsets(when):
    """パーティションごとの offset の合計"""
    return sum(int(line.rsplit(":", 1)[1]) for line in run("kafka-get-offsets", "--topic", topic, "--time", when).splitlines())


def bucket(prefix):
    """RustFS にある、大きさの合計とファイルの数"""
    key, sizes, token = kube.secret("rustfs-kafka"), [], ""
    with kube.forward("rustfs-svc", 9000) as url:
        while token is not None:
            query = f"/shiosai-kafka?list-type=2&prefix={prefix}" + (f"&continuation-token={quote(token, safe='')}" if token else "")
            request = AWSRequest("GET", url + query, headers={"x-amz-content-sha256": "UNSIGNED-PAYLOAD"})
            SigV4Auth(Credentials(key["access"], key["secret"]), "s3", "us-east-1").add_auth(request)
            page = ElementTree.fromstring(kube.http("GET", request.url, None, dict(request.headers))[1])
            sizes += [int(e.text) for e in page.findall(".//{*}Size")]
            token = page.findtext("{*}NextContinuationToken")
    return sum(sizes), len(sizes)


if topic == "--bucket":
    print(f"RustFS に残っているファイル：{bucket('')[1]} 個")
    sys.exit()
disks = json.loads(run("kafka-log-dirs", "--describe", "--topic-list", topic).splitlines()[-1])
local = sum(p["size"] for b in disks["brokers"] for d in b["logDirs"] for p in d["partitions"])
remote, objects = bucket(topic + "-")
first, kept, last = offsets("earliest"), offsets("earliest-local"), offsets("latest")
print(f"ブローカー {local / 1e6:6,.0f} MB（複製 3 つの合計）  ここにある     {last - kept:9,} 件")
print(f"RustFS     {remote / 1e6:6,.0f} MB（ファイル {objects:3} 個）    ここだけにある {kept - first:9,} 件")
