"""測った値を集める。Kubernetes、kubelet、RustFS、Prometheus に聞く。書き込みはしない"""
import hashlib
import hmac
import json
import os
import ssl
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

SECRETS = "/var/run/secrets/kubernetes.io/serviceaccount/"
UNIT = {"Ki": 2**10, "Mi": 2**20, "Gi": 2**30, "Ti": 2**40, "m": 1e-3, "k": 1e3, "M": 1e6, "G": 1e9}
GB = 2**30


def number(text):
    """「500m」「2Gi」を数にする"""
    for unit, size in UNIT.items():
        if str(text).endswith(unit):
            return float(text[:-len(unit)]) * size
    return float(text)


def get(url, headers=None, context=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=20, context=context) as r:
        return r.read()


def bearer():
    return {"Authorization": "Bearer " + open(SECRETS + "token").read()}


def kube(path):
    return json.loads(get("https://kubernetes.default.svc" + path, bearer(), ssl.create_default_context(cafile=SECRETS + "ca.crt")))


def kubelet(address):
    """ノードの kubelet に、Pod ごとの使った量を聞く。kind の証明書は自己署名なので、確かめない"""
    loose = ssl.create_default_context()
    loose.check_hostname, loose.verify_mode = False, ssl.CERT_NONE
    return json.loads(get(f"https://{address}:10250/stats/summary", bearer(), loose))["pods"]


def prometheus(query):
    url = "http://prometheus.monitoring:9090/api/v1/query?" + urllib.parse.urlencode({"query": query})
    return [(r["metric"], float(r["value"][1])) for r in json.loads(get(url))["data"]["result"]]


def pods():
    """動いている Pod の、予約（requests）と、使った量"""
    used = {}
    nodes = kube("/api/v1/nodes")["items"]
    for node in nodes:
        address = next(a["address"] for a in node["status"]["addresses"] if a["type"] == "InternalIP")
        for p in kubelet(address):
            used[p["podRef"]["namespace"], p["podRef"]["name"]] = (
                p.get("cpu", {}).get("usageNanoCores", 0) / 1e9, p.get("memory", {}).get("workingSetBytes", 0) / GB)
    found = []
    for p in kube("/api/v1/pods?fieldSelector=status.phase%3DRunning")["items"]:
        key = p["metadata"]["namespace"], p["metadata"]["name"]
        asked = [c.get("resources", {}).get("requests", {}) for c in p["spec"]["containers"]]
        found.append({"namespace": key[0], "pod": key[1], "app": p["metadata"].get("labels", {}).get("app", ""),
                      "batch": p["spec"].get("schedulerName") == "yunikorn",
                      "cpu": sum(number(a.get("cpu", 0)) for a in asked), "memory": sum(number(a.get("memory", 0)) for a in asked) / GB,
                      "cpu_used": used.get(key, (0, 0))[0], "memory_used": used.get(key, (0, 0))[1]})
    # kind のノードは、どれも端末の全部を自分の大きさとして名乗る。一台分だけを数える
    size = nodes[0]["status"]["capacity"]
    return {"cpu": number(size["cpu"]), "memory": number(size["memory"]) / GB}, found


def disks():
    """予約したディスク（PVC）の大きさ"""
    return [(c["metadata"]["namespace"], c["metadata"]["name"], number(c["status"]["capacity"]["storage"]) / GB)
            for c in kube("/api/v1/persistentvolumeclaims")["items"] if c["status"]["phase"] == "Bound"]


def flink_jobs():
    """動いている Flink のジョブの番号と、名前"""
    found = kube("/apis/flink.apache.org/v1beta1/flinkdeployments")["items"]
    return {d["status"]["jobStatus"]["jobId"]: d["metadata"]["name"] for d in found if d.get("status", {}).get("jobStatus", {}).get("jobId")}


def s3(path, query=""):
    """RustFS に、一覧を頼む（SigV4 の署名）"""
    host, now = "rustfs-svc.lakehouse:9000", datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    empty, scope = hashlib.sha256(b"").hexdigest(), f"{now[:8]}/us-east-1/s3/aws4_request"
    signed = "host;x-amz-content-sha256;x-amz-date"
    request = f"GET\n{path}\n{query}\nhost:{host}\nx-amz-content-sha256:{empty}\nx-amz-date:{now}\n\n{signed}\n{empty}"
    text = f"AWS4-HMAC-SHA256\n{now}\n{scope}\n{hashlib.sha256(request.encode()).hexdigest()}"
    key = ("AWS4" + os.environ["S3_SECRET"]).encode()
    for part in scope.split("/"):
        key = hmac.new(key, part.encode(), hashlib.sha256).digest()
    sign = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
    return ET.fromstring(get(f"http://{host}{path}" + (f"?{query}" if query else ""), {
        "x-amz-date": now, "x-amz-content-sha256": empty,
        "Authorization": f"AWS4-HMAC-SHA256 Credential={os.environ['S3_ACCESS']}/{scope}, SignedHeaders={signed}, Signature={sign}"}))


def objects():
    """（バケット, キー, 大きさ）を、一つずつ返す"""
    names = "{http://s3.amazonaws.com/doc/2006-03-01/}"
    for bucket in [b.text for b in s3("/").iter(names + "Name")]:
        token = None
        while True:
            query = {"list-type": "2", "max-keys": "1000", **({"continuation-token": token} if token else {})}
            page = s3(f"/{bucket}", urllib.parse.urlencode(sorted(query.items()), quote_via=urllib.parse.quote))
            for o in page.findall(names + "Contents"):
                yield bucket, o.find(names + "Key").text, int(o.find(names + "Size").text)
            token = page.findtext(names + "NextContinuationToken")
            if not token:
                break


def topics():
    """トピックごとの、三台分のログの大きさ（GB）と、ゾーンをまたいで写した量（1 か月あたりの GB）"""
    size = {m["topic"]: v / GB for m, v in prometheus('sum by (topic) (kafka_log_log_size)')}
    wrote = prometheus('sum by (topic) (rate(kafka_server_brokertopicmetrics_bytesinpersec_total{topic!=""}[1h]))')
    copies = {t: v for t, v in ((m["topic"], v) for m, v in prometheus("count by (topic) (count by (topic, instance) (kafka_log_log_size))"))}
    return {t: {"disk": gb, "zone": dict((m["topic"], v) for m, v in wrote).get(t, 0) * (copies[t] - 1) * 3600 / GB} for t, gb in size.items()}
