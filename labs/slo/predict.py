"""満杯になる時刻の予測を、あとから答え合わせする（第50章）。予測は、直近の増え方を、まっすぐ延ばす"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "monitoring"))
from ask import ask, table  # noqa: E402

full = ask("spool_full_timestamp_seconds")
if not full:
    raise SystemExit("まだ満杯になっていません")
full = full[0][1][-1][1]
start = full - 60 * 13
clock = lambda t: datetime.fromtimestamp(t).strftime("%H:%M:%S")  # noqa: E731
rows = [["見た時刻", "使った割合", "5 分の傾向では", "ずれ", "2 分の傾向では", "ずれ"]]
for t in range(int(start), int(full), 60):
    used = ask("1 - spool_free_bytes / spool_size_bytes", at=t)
    if not used:
        continue
    row = [clock(t), f"{used[0][1][-1][1]:.0%}"]
    for w in ("5m", "2m"):
        slope = ask(f"spool_free_bytes / -deriv(spool_free_bytes[{w}])", at=t)
        left = slope[0][1][-1][1] if slope else None
        row += [clock(t + left), f"{(t + left - full) / 60:+.1f} 分"] if left and 0 < left < 86400 else ["-", "-"]
    rows.append(row)
table(rows)
print("本当に満杯になった時刻：", clock(full))
