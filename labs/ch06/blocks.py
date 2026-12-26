#!/usr/bin/env python3
"""第6章：ファイルのブロックの大きさと、置かれているノードを表示する

    labs/ch06/blocks.py /shiosai/clicks/2026-11.jsonl
"""
import json
import sys
import urllib.request

url = f"http://localhost:9870/webhdfs/v1{sys.argv[1]}?op=GETFILEBLOCKLOCATIONS&user.name=hadoop"
blocks = json.load(urllib.request.urlopen(url))["BlockLocations"]["BlockLocation"]
for i, b in enumerate(blocks):
    print(f"ブロック {i}  {b['length']:>11,} バイト  {' '.join(sorted(b['hosts']))}")
