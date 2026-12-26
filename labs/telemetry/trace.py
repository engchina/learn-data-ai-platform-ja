"""トレースを、木の形で表示する

    trace.py <トレースの番号>            番号で引く
    trace.py --find '<TraceQL>' [件数] [何分前から]   当てはまるものを、長い順に並べる
"""
import base64
import json
import subprocess
import sys
import time
from urllib.parse import urlencode

API = "/api/v1/namespaces/monitoring/services/tempo:3200/proxy/api/"


def get(path):
    done = subprocess.run(["kubectl", "--context", "kind-shiosai-a", "get", "--raw", API + path], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(done.stderr.strip()[:300])
    return json.loads(done.stdout)


def hexid(text):
    return base64.b64decode(text).hex() if text and len(text) not in (16, 32) else text


def spans(trace):
    """[(番号, 親, 始まり, 終わり, サービス, 名前), …]"""
    found = get(f"v2/traces/{trace}")["trace"]
    for resource in found.get("resourceSpans", []):
        service = next(a["value"]["stringValue"] for a in resource["resource"]["attributes"] if a["key"] == "service.name")
        for scope in resource["scopeSpans"]:
            for s in scope["spans"]:
                yield (hexid(s["spanId"]), hexid(s.get("parentSpanId", "")), int(s["startTimeUnixNano"]) / 1e6,
                       int(s["endTimeUnixNano"]) / 1e6, service, s["name"])


def tree(trace):
    rows = sorted(spans(trace), key=lambda r: r[2])
    ids, first = {r[0] for r in rows}, rows[0][2]
    print("始まり（ミリ秒）  かかった時間  サービス")

    def show(parent, depth):
        for number, up, start, end, service, name in rows:
            if up == parent or (parent is None and up not in ids):
                print(f"{start - first:>14,.0f}  {end - start:>10,.1f}  {'  ' * depth}{service}：{name}")
                show(number, depth + 1)
    show(None, 0)


if __name__ == "__main__":
    if sys.argv[1] == "--find":
        now = int(time.time())
        query = urlencode({"q": sys.argv[2], "limit": 1000, "start": now - 60 * int(sys.argv[4] if len(sys.argv) > 4 else 30), "end": now})
        found = sorted(get("search?" + query).get("traces", []), key=lambda t: -t.get("durationMs", 0))
        for t in found[:int(sys.argv[3]) if len(sys.argv) > 3 else 5]:
            print(f"{t['traceID'].zfill(32)}  {t.get('durationMs', 0):>7,} ミリ秒  {t['rootServiceName']}：{t['rootTraceName']}")
    else:
        tree(sys.argv[1])
