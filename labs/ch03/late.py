#!/usr/bin/env python3
"""第3章：起きた時刻から 1 分以上遅れて届いたクリックを数える（同じ event_id は一度だけ数える）。"""
import json
from datetime import datetime
from pathlib import Path

CLICKS = Path(__file__).resolve().parents[2] / "data/out/small/clicks"
seen, delays = set(), []
for path in sorted(CLICKS.glob("*.jsonl")):
    for line in path.open(encoding="utf-8"):
        e = json.loads(line)
        if e["event_id"] in seen:
            continue
        seen.add(e["event_id"])
        gap = datetime.fromisoformat(e["arrived_at"]) - datetime.fromisoformat(e["event_time"])
        if gap.total_seconds() >= 60:
            delays.append(gap.total_seconds() / 60)
print(f"イベント {len(seen):,} 件")
print(f"1 分以上の遅れ {len(delays):,} 件（{len(delays) / len(seen):.1%}）")
print(f"いちばん長い遅れ {max(delays):.1f} 分")
