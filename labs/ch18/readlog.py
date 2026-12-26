"""第18章：読み手の記録をまとめる。読んだ表ごとの回数と時間、売上の値が変わった時刻、失敗を出す"""
import re
import sys
from statistics import median

rows = [m.groups() for m in (re.match(r"(\S+) (old|new) ([\d.]+) 秒 (成功|失敗) (.*)", line) for line in open(sys.argv[1])) if m]
print("変わったところ")
last = None
for at, source, _, state, text in rows:
    now = (source, state, text)
    if now != last:
        print(f"  {at}  {source}  {state}  {text}")
    last = now
for name in ("old", "new"):
    mine = [r for r in rows if r[1] == name]
    if mine:
        times = [float(r[2]) for r in mine]
        print(f"{name}：{len(mine)} 回、失敗 {sum(r[3] == '失敗' for r in mine)} 回、読む時間の中央値 {median(times):.2f} 秒、最大 {max(times):.2f} 秒")
