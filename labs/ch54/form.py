#!/usr/bin/env python3
"""第54章：レビューの指摘に、必要な部分がそろっているかを見る

    python3 labs/ch54/form.py <レビューのファイル>

見るのは形だけ。中身が正しいか、相手にどう届くかは、読んで確かめる。
"""
import re
import sys

HEAD = re.compile(r"^\S+:[\d-]+ (必ず|推奨|好み) ")
BLAME = re.compile(r"なぜ|どうして|普通は|常識|ちゃんと|だめ|ありえ|当たり前|あなた")
PARTS = ("理由：", "問い：", "確かめ：")

text = open(sys.argv[1], encoding="utf-8").read()
blocks = re.split(r"\n(?=\S+:[\d-]+ )", "\n" + text)
ng = 0
if "良い所：" not in text:
    ng += 1
    print("全体：良い所がない")
for b in blocks:
    b = b.strip()
    if not (m := HEAD.match(b)):
        continue
    if m[1] == "好み":
        lack = [] if "構いません" in b else ["直さなくてよいという断り"]
    else:
        lack = [p[:-1] for p in PARTS if p not in b]
    notes = ["ない：" + "、".join(lack)] if lack else []
    if words := BLAME.findall(b):
        notes.append("責める言葉：" + "、".join(words))
    if notes:
        ng += 1
        print(f"{b.split()[0]} {m[1]}　" + "　".join(notes))
print("形はそろっています" if not ng else f"直すところ {ng} 件")
sys.exit(1 if ng else 0)
