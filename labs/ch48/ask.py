"""回答のサービスに聞く：ask.py <問い>"""
import sys

import httpx

r = httpx.post("http://answer:8000/answer", json={"question": sys.argv[1]}, timeout=300).raise_for_status().json()
print(f"答え：{r['answer']}（根拠 {'、'.join(r['sources']) or 'なし'}、{r['seconds']} 秒）")
print(f"調べた関係：{r['relation'] or 'なし'}")
for i, text in r["evidence"].items():
    print(f"  [{i}] {text}"[:36] + "…")
