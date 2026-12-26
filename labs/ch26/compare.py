"""第26章：ウィンドウの結果を、元のファイルと比べる。標準入力に、トピック clicks-windows の値を渡す

    compare.py <元のファイル…>
"""
import json
import sys
from collections import Counter

counted = {r["window_start"][:16]: r["clicks"] for r in map(json.loads, (s for s in sys.stdin if s.startswith("{")))}
truth = Counter()
for name in sys.argv[1:]:
    with open(name) as f:
        truth.update(json.loads(row)["event_time"][:16] for row in f)
lost = sum(truth.values()) - sum(counted.values())
wrong = sum(1 for m in truth if truth[m] != counted.get(m))
print(f"数えた {sum(counted.values()):,} 件、数えなかった {lost:,} 件（{lost / sum(truth.values()):.2%}）、答えが違う分 {wrong:,} / {len(truth):,}")
