#!/usr/bin/env python3
"""出品を少しだけ選び、説明文を書かせて表示する。使い方：write.py <件数>"""
import http.client
import sys

from load import ask
from prompts import listings

conn = http.client.HTTPConnection("localhost", 8046, timeout=300)
for row in listings(int(sys.argv[1])):
    r = ask(conn, row, 256)
    print(f"{row['title']}（{row['category']}）：入力 {r['input']}、出力 {r['output']} トークン、{r['total']:.2f} 秒")
    print(f"  {r['text']}")
