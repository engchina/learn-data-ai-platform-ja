#!/usr/bin/env bash
# 第11章：DataNode ごとの使用量、使用率、ブロックの数、状態、版を並べる（active の NameNode に聞く）
python3 - <<'P'
import json, urllib.request
for port in (9870, 9871):
    try:
        bean = json.load(urllib.request.urlopen(f"http://localhost:{port}/jmx?qry=Hadoop:service=NameNode,name=NameNodeInfo"))["beans"][0]
        state = json.load(urllib.request.urlopen(f"http://localhost:{port}/jmx?qry=Hadoop:service=NameNode,name=NameNodeStatus"))["beans"][0]
    except OSError:
        continue
    if state["State"] == "active":
        print("名前      使用量   使用率  ブロック  状態              版")
        for name, n in sorted(json.loads(bean["LiveNodes"]).items()):
            print(f"{name.split(':')[0]}  {n['usedSpace'] / 2**30:>7.2f} GB  {n['blockPoolUsedPercent']:>5.2f}%  {n['numBlocks']:>7,}  {n['adminState']:<16}  {n['version']}")
P
