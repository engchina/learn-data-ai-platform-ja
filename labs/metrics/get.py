"""指標の API に聞く。値は 1 行ずつ、ほかの答えは JSON で表示する

    python3 labs/metrics/get.py /metrics
    python3 labs/metrics/get.py /metrics/gmv/values first=2026-11-01 last=2026-11-30 by=category
"""
import json
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "lakehouse"))
import kube  # noqa: E402

path, *params = sys.argv[1:]
query = urllib.parse.urlencode(dict(p.split("=", 1) for p in params))
with kube.forward("metrics-api", 8000) as url:
    code, raw = kube.http("GET", f"{url}{path}?{query}", allow=(400, 404, 422))
got = json.loads(raw)
if code != 200:
    print(f"HTTP {code}：{got['detail']}")
elif "rows" in got:
    print(f"{got['label']}（{got['unit']}）、スナップショット {got['snapshot']}")
    for row in got["rows"]:
        print("  " + "  ".join(f"{v:,}" if isinstance(v, int) else str(v) for v in row.values()))
else:
    print(json.dumps(got, ensure_ascii=False, indent=2))
