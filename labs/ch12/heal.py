#!/usr/bin/env python3
"""第12章：dn3 から、指定した場所のブロックだけを失わせ、HDFS が作り直すまでを測る。

    python3 labs/ch12/heal.py /shiosai/ec-test/rep

1. fsck で、その場所のブロックの番号を調べる
2. dn3 のボリュームから、その番号のブロックのファイルを消し、dn3 を起動し直す
3. 不足に気付いた時刻から、健全に戻る時刻までを測る
"""
import json
import re
import subprocess
import sys
import time
import urllib.request

path = sys.argv[1]
assert path.startswith("/shiosai/ec-test/"), "演習用の場所だけを指定します"


def client(*command):
    return subprocess.run(["docker", "exec", "shiosai-client", *command], capture_output=True, text=True).stdout


def dn3(script, *arguments):
    return subprocess.run(["docker", "exec", "-i", "shiosai-dn3", "bash", "-s", "--", *arguments], input=script,
                          capture_output=True, text=True).stdout


def metrics(nodes):
    """DataNode が、イレイジャー・コーディングの作り直しで読んだ量と書いた量（起動してからの合計）"""
    read = write = 0
    for n in nodes:
        text = subprocess.run(["docker", "exec", f"shiosai-dn{n}", "curl", "-s",
                               "http://localhost:9864/jmx?qry=Hadoop:service=DataNode,name=DataNodeActivity-*"],
                              capture_output=True, text=True).stdout
        bean = json.loads(text)["beans"][0]
        read += bean["EcReconstructionBytesRead"]
        write += bean["EcReconstructionBytesWritten"]
    return read, write


port = next(p for p in (9870, 9871) if json.load(urllib.request.urlopen(
    f"http://localhost:{p}/jmx?qry=Hadoop:service=NameNode,name=NameNodeStatus"))["beans"][0]["State"] == "active")


def missing():
    text = urllib.request.urlopen(f"http://localhost:{port}/fsck?ugi=hadoop&path={path}").read().decode()
    return sum(int(n) for n in re.findall(r"(?:Under-replicated blocks|Under-erasure-coded block groups):\s+(\d+)", text))


report = client("hdfs", "fsck", path, "-files", "-blocks")
numbers = []
for block in re.findall(r"blk_(-?\d+)_", report):
    numbers += [str(int(block) + i) for i in range(3)] if int(block) < 0 else [block]   # EC は続き番号の 3 ブロック
removed = dn3('''cd /data/data/current
for b in "$@"; do find . -path "*finalized*" -name "blk_$b" -printf "%s\\n" -delete; find . -path "*finalized*" -name "blk_${b}_*.meta" -delete; done''', *numbers).split()
assert removed, "消すブロックが見つかりません"
print(f"dn3 から消した：{len(removed)} ブロック、{sum(map(int, removed)) / 2**20:,.0f} MB")
before = metrics((1, 2))   # dn3 は起動し直すので 0 から数える
subprocess.run(["docker", "restart", "shiosai-dn3"], capture_output=True)
while not (count := missing()):
    time.sleep(0.5)
began = time.time()
print(f"気付いた：不足 {count}")
while missing():
    time.sleep(0.5)
print(f"直った：{time.time() - began:.0f} 秒")
if "/ec" in path.removeprefix("/shiosai/ec-test"):
    read, write = metrics((1, 2, 3))
    print(f"作り直しに読んだ量 {(read - before[0]) / 2**20:,.0f} MB、書いた量 {(write - before[1]) / 2**20:,.0f} MB")
