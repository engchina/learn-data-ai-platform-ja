#!/usr/bin/env python3
"""第54章：レビューの指摘を、正解の一覧 problems.json と照らす

    python3 labs/ch54/match.py <レビューのファイル>

指摘は、1 件 1 行で「ファイル:行 重さ 起きること」と書く。行は「15-18」でもよい。
行の番号と、使っている言葉で探すので、当たらないことがある。最後は目で読む。
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

LINE = re.compile(r"^\W*([\w.]+\.(?:py|sh)):(\d+)(?:-(\d+))?\W*\s*(必ず|推奨|好み)\W*\s*(.+)$")


def findings(text):
    found = []
    for line in text.splitlines():
        if m := LINE.match(line):
            a = int(m[2])
            found.append({"file": m[1], "a": a, "b": int(m[3] or a), "weight": m[4], "text": m[5]})
    return found


def score(p, f):
    """行が重なれば、当てはまる言葉の数。重ならなければ 0"""
    near = any(f["a"] <= b + 1 and a - 1 <= f["b"] for a, b in p["lines"])
    return len(set(re.findall(p["words"], f["text"]))) if near and p["file"] == f["file"] else 0


def cut(text, width):
    """端末の幅に収まるように切る（全角は 2 と数える）"""
    out = ""
    for c in text:
        width -= 2 if unicodedata.east_asian_width(c) in "FWA" else 1
        if width < 0:
            return out + "…"
        out += c
    return out


def main():
    problems = json.loads((Path(__file__).parent / "problems.json").read_text(encoding="utf-8"))
    hits, others = [[] for _ in problems], []
    for f in findings(Path(sys.argv[1]).read_text(encoding="utf-8")):
        points = [score(p, f) for p in problems]
        if max(points):
            hits[points.index(max(points))].append(f)
        else:
            others.append(f)
    for p, fs in zip(problems, hits):
        if not fs:
            result = "見逃し　"
        elif any(f["weight"] == p["weight"] for f in fs):
            result = "見つけた"
        else:
            result = "重さ違い"
        note = f"（指摘は「{fs[0]['weight']}」）" if result == "重さ違い" else ""
        print(f"{result}  {p['weight']}  {p['title']}{note}")
    serious = [bool(h) for p, h in zip(problems, hits) if p["weight"] != "好み"]
    print(f"\n問題 {len(serious)} 件のうち、見つけたのは {sum(serious)} 件")
    if others:
        print(f"正解の一覧にない指摘 {len(others)} 件")
        for f in others:
            print("  " + cut(f"{f['file']}:{f['a']} {f['weight']} {f['text']}", 72))


if __name__ == "__main__":
    main()
