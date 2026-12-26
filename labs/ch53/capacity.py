"""拠点 B に写す量を見積もる（第53章）。測った値と、仮定を分けて書き、低い・中くらい・高い、の三つで出す"""
import json
import sys
from collections import Counter
from pathlib import Path

DATA = Path(sys.argv[1] if len(sys.argv) > 1 else "data/out/medium")
DAY = "2026-11-27"      # 売出しの日


def measured(kind):
    """（1 日の件数、いちばん混む 1 分の件数、1 件の大きさ）"""
    minutes, size = Counter(), 0
    for line in open(DATA / kind / f"{DAY}.jsonl"):
        minutes[json.loads(line)["event_time"][:16]] += 1
        size += len(line.encode())
    total = sum(minutes.values())
    return total, max(minutes.values()), size / total


print("測った値（演習データの、売出しの日）")
seen = {k: measured(k) for k in ("clicks", "order_events")}
for kind, (total, peak, size) in seen.items():
    print(f"  {kind:<13} 1 日 {total:>9,} 件　混む 1 分 {peak:>6,} 件　1 件 {size:.0f} バイト")
print("  圧縮（zstd）で 5 分の 1（第22章）")

total_clicks, peak_clicks, click = seen["clicks"]
total_orders, peak_orders, order = seen["order_events"]
flat = (total_clicks / 1440) / peak_clicks                  # 1 日をならした量は、混む 1 分の何割か
share = (peak_orders * order) / (peak_clicks * click)       # 注文のイベントは、クリックの何割の量か
print(f"  1 日をならすと、混む 1 分の {flat:.0%}。注文のイベントの量は、クリックの {share:.0%}\n")

CASES = {
    "低い": {"混むときのクリック（圧縮前、MB/秒）": 20},
    "中くらい": {"混むときのクリック（圧縮前、MB/秒）": 40},
    "高い": {"混むときのクリック（圧縮前、MB/秒）": 80},
}
rows = {"写す量（混むとき、MB/秒）": [], "要る回線（Mbps。半分は空けておく）": [], "拠点 B のディスク（TB。7 日、複製 3）": []}
for c in CASES.values():
    raw = c["混むときのクリック（圧縮前、MB/秒）"] * (1 + share)
    copy = raw / 5
    values = [copy, copy * 8 * 2, copy * flat * 86400 * 7 * 3 / 1e6]
    for row, v in zip(rows.values(), values):
        row.append(v)
line = lambda name, values: print("  " + name + "：" + " ／ ".join(f"{v:,.1f}" if v < 10 and v != int(v) else f"{v:,.0f}" for v in values))  # noqa: E731
print("仮定（低い ／ 中くらい ／ 高い）")
for key in CASES["低い"]:
    line(key, [c[key] for c in CASES.values()])
print("\n見積り（低い ／ 中くらい ／ 高い）")
for name, values in rows.items():
    line(name, values)
