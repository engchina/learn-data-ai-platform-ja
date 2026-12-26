"""第19章：ブローカーの Pod のゾーンと、パーティションの複製のゾーンを確かめる

    zones.py [トピック]
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

TOPIC = (sys.argv[1:] or ["clicks"])[0]
RUN = Path(__file__).resolve().parents[1] / "kafka" / "run.sh"


def kube(*args):
    return json.loads(subprocess.run(["kubectl", "--context", "kind-shiosai-a", *args, "-o", "json"], capture_output=True, text=True, check=True).stdout)["items"]


zones = {n["metadata"]["name"]: n["metadata"]["labels"].get("topology.kubernetes.io/zone") for n in kube("get", "nodes")}
where = {}
print("Pod の置き場所")
for pod in kube("-n", "kafka", "get", "pods", "-l", "strimzi.io/component-type=kafka"):
    name = pod["metadata"]["name"]
    number, zone = int(name.rsplit("-", 1)[1]), zones[pod["spec"]["nodeName"]]
    where[number] = zone
    print(f"  {name:<28}{zone}")

print(f"トピック {TOPIC} の複製の置き場所")
text = subprocess.run([str(RUN), "kafka-topics", "--describe", "--topic", TOPIC], capture_output=True, text=True, check=True).stdout
leaders, bad = Counter(), 0
for p, leader, replicas, isr in re.findall(r"Partition: (\d+)\s+Leader: (\d+)\s+Replicas: ([\d,]+)\s+Isr: ([\d,]+)", text):
    spread = [where[int(r)] for r in replicas.split(",")]
    leaders[where[int(leader)]] += 1
    bad += len(set(spread)) < len(spread)
    print(f"  {p}  リーダー {leader}（{where[int(leader)]}）  複製 {replicas}（{'、'.join(spread)}）  ISR {len(isr.split(','))} 台")
print("ゾーンごとのリーダーの数：" + "、".join(f"{z}={n}" for z, n in sorted(leaders.items())))
print(f"複製が同じゾーンに重なるパーティション：{bad}")
sys.exit(1 if bad else 0)
