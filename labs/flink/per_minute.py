"""第25章：トピック clicks-per-minute の最後の値と、元のファイルを、1 分ごとに比べる

    per_minute.py <元のファイル…>   標準入力に、トピックを読んだ「キー タブ 値」の行を渡す
"""
import json
import sys
from collections import Counter, defaultdict

counted = {}
lines = 0
for row in sys.stdin:
    key, _, value = row.rstrip("\n").partition("\t")
    if key.startswith("{"):
        lines += 1
        value = json.loads(value)
        counted[json.loads(key)["minute"]] = (value["clicks"], value["users"])
clicks, users = Counter(), defaultdict(set)
for name in sys.argv[1:]:
    with open(name) as f:
        for row in map(json.loads, f):
            minute = row["event_time"][:16]
            clicks[minute] += 1
            users[minute].update([row["user_id"]] if row["user_id"] else [])
truth = {m: (n, len(users[m])) for m, n in clicks.items()}
print(f"トピックの行 {lines:,}、分の種類 {len(counted):,}、クリックの合計 {sum(n for n, _ in counted.values()):,}")
print(f"元のファイル：分の種類 {len(truth):,}、クリックの合計 {sum(clicks.values()):,}")
print("1 分ごとに、クリックの数と人の数を比べて、すべて同じ" if counted == truth else f"違う分：{sum(1 for m in truth.keys() | counted.keys() if truth.get(m) != counted.get(m))}")
