#!/usr/bin/env python3
"""第12章：複製が足りないブロックの数を、1 分あけて 2 回調べ、そろうまでの時間を見積もる。"""
import json
import time
import urllib.request


def lack():
    for port in (9870, 9871):
        url = f"http://localhost:{port}/jmx?qry=Hadoop:service=NameNode,name=FSNamesystem"
        bean = json.load(urllib.request.urlopen(url))["beans"][0]
        if bean["tag.HAState"] == "active":
            return bean["UnderReplicatedBlocks"]


first = lack()
print(f"複製が足りないブロック {first:,}")
time.sleep(60)
second = lack()
print(f"1 分後 {second:,}（1 分で {first - second:,} 直った）")
if first > second:
    print(f"この速さなら、そろうまで {second / (first - second) / 60:.1f} 時間")
