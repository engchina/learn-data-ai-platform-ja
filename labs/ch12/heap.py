#!/usr/bin/env python3
"""第12章：NameNode のヒープのうち、本当に使われている量を測る（もう使わない分は、先に片付けさせる）。"""
import json
import subprocess
import urllib.request


def ask(port, name):
    url = f"http://localhost:{port}/jmx?qry=Hadoop:service=NameNode,name={name}"
    return json.load(urllib.request.urlopen(url))["beans"][0]


def run(*command):
    return subprocess.run(["docker", "exec", *command], capture_output=True, text=True, check=True).stdout


node, port = next((n, p) for n, p in (("nn1", 9870), ("nn2", 9871)) if ask(p, "NameNodeStatus")["State"] == "active")
pid = run(f"shiosai-{node}", "pgrep", "-f", "namenode.NameNode").split()[0]
rows = [line.split() for line in run(f"shiosai-{node}", "jmap", "-histo:live", pid).splitlines() if line.strip()]
total = int(next(r for r in rows if r[0] == "Total")[2])
print(f"使用中のヒープ {total / 2**20:.1f} MB")
for kind in ("INodeFile", "INodeDirectory", "BlockInfoContiguous"):
    row = next(r for r in rows if r[3:] and r[3].endswith("." + kind))
    print(f"    {kind:<20} {int(row[1]):>9,} 個  {int(row[2]) / 2**20:>5.1f} MB")
