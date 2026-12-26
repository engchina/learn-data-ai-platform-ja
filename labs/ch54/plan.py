#!/usr/bin/env python3
"""第54章：90 日の計画に、必要な項目がそろい、章の題が本と合っているかを見る

    python3 labs/ch54/plan.py [計画のファイル]
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PARTS = ("できるようになること", "通る章", "確かめ方", "教える側の仕事", "まだ任せないこと")
plan = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "labs/ch54/plan.md").read_text(encoding="utf-8")
ng = 0
for stage in re.split(r"^## ", plan, flags=re.M)[1:]:
    lack = [p for p in PARTS if f"- {p}\n" not in stage]
    chapters = re.findall(r"第(\d+)章「(.+?)」", stage)
    wrong = []
    for n, title in chapters:
        book = next(ROOT.glob(f"course/*/ch{int(n):02d}.md")).read_text(encoding="utf-8").split("\n")[0]
        if book != f"# 第{n}章　{title}":
            wrong.append(f"第{n}章")
    ng += bool(lack or wrong)
    print(f"{stage.split('：')[0]}：項目 {len(PARTS) - len(lack)}/{len(PARTS)}、章 {len(chapters)}、題の違い {len(wrong)}", *lack, *wrong)
sys.exit(1 if ng else 0)
