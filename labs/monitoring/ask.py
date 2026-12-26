"""Prometheus に PromQL で聞き、表にする

    python3 labs/monitoring/ask.py '<PromQL>' [表示するラベル…]
    python3 labs/monitoring/ask.py --since 5m --step 30s '<PromQL>' [表示するラベル…]     時間の変化
"""
import argparse
import json
import subprocess
import sys
import time
import unicodedata
from datetime import datetime
from urllib.parse import urlencode

SECONDS = {"s": 1, "m": 60, "h": 3600}
API = "/api/v1/namespaces/monitoring/services/prometheus:9090/proxy/api/v1/"


def seconds(text):
    return float(text[:-1]) * SECONDS[text[-1]]


def ask(query, since=None, step="15s", at=None):
    """[(ラベル, [(時刻, 値), …]), …] を返す"""
    if since:
        end = at or time.time()
        path = "query_range?" + urlencode({"query": query, "start": end - seconds(since), "end": end, "step": step})
    else:
        path = "query?" + urlencode({"query": query, **({"time": at} if at else {})})
    done = subprocess.run(["kubectl", "--context", "kind-shiosai-a", "get", "--raw", API + path], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(done.stderr.strip()[:300])
    return [(r["metric"], [(float(t), float(v)) for t, v in r.get("values", [r.get("value")])]) for r in json.loads(done.stdout)["data"]["result"]]


def number(value):
    if value != value or value in (float("inf"), float("-inf")):      # 0 で割ったときなど、値がない
        return "-"
    return f"{value:,.0f}" if value == int(value) else f"{value:,.3f}"


def table(rows):
    def width(text):
        return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)
    sizes = [max(width(r[i]) for r in rows) for i in range(len(rows[0]))]
    for row in rows:
        print("  ".join(c + " " * (s - width(c)) for c, s in zip(row, sizes)).rstrip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--since")
    parser.add_argument("--step", default="15s")
    parser.add_argument("query")
    parser.add_argument("labels", nargs="*")
    a = parser.parse_args()
    found = ask(a.query, a.since, a.step)
    if not found:
        sys.exit("当てはまる指標がありません")
    names = a.labels or sorted({k for m, _ in found for k in m if k != "__name__"})
    found.sort(key=lambda r: [r[0].get(n, "") for n in names])
    if a.since:
        times = sorted({t for _, v in found for t, _ in v})
        head = [" ".join(m.get(n, "") for n in names) or "値" for m, _ in found]
        table([["時刻", *head]] + [[datetime.fromtimestamp(t).strftime("%H:%M:%S"), *(number(dict(v)[t]) if t in dict(v) else "-" for _, v in found)] for t in times])
    else:
        table([[*names, "値"]] + [[*(m.get(n, "") for n in names), number(v[-1][1])] for m, v in found])
