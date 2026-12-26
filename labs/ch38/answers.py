"""第38章：見つけた重なりを、演習データに埋め込んだ正解と照らす

    labs/dataspec/ds.sh overlap | python3 labs/ch38/answers.py
"""
import json
import re
import sys
from pathlib import Path

right = json.loads((Path(__file__).parents[2] / "data/out/medium/answers.json").read_text())
same, within = [], {}
for line in sys.stdin:
    if line.startswith("同じ計算"):
        same.append(sorted(re.findall(r"[a-z_]+", line)))
    if line.startswith("含まれる計算"):
        a, b = re.findall(r"[a-z_]+", line)
        within[a] = b
for title, got, want in (("同じ計算の組", sorted(same), sorted(map(sorted, right["duplicate_datasets"]))),
                         ("含まれる計算", within, right["derivable_datasets"])):
    print(f"{'OK' if got == want else 'NG'}  {title}：見つけた {len(got)}、埋め込んだ {len(want)}")
