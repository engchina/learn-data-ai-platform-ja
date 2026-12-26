#!/usr/bin/env python3
"""load.py の結果を表にする。

    python3 labs/ch46/table.py base-1 base-4          # 待ち時間と処理量
    python3 labs/ch46/table.py --text base-16 int8-16  # 書かれた文が決まりを守ったか

TTFT は最初の文字までの時間（ミリ秒）、TPOT は 2 文字目からの 1 トークンあたりの時間（ミリ秒）。
どちらも、中央値と、遅いほうから 5% の境目（95%）を並べる。全体は、頼んでから書き終わるまで（秒）。
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / ".lab/ch46"
ALLERGY = "原材料とアレルギーの表示をご確認ください"


def percentile(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * p / 100))]


def speed(r):
    q, s = r["requests"], r["server"]
    ttft, tpot = [x["ttft"] * 1000 for x in q], [x["tpot"] * 1000 for x in q]
    return [r["users"], len(q), f"{percentile(ttft, 50):.0f}", f"{percentile(ttft, 95):.0f}",
            f"{percentile(tpot, 50):.1f}", f"{percentile(tpot, 95):.1f}",
            f"{percentile([x['total'] for x in q], 95):.2f}", f"{s['generation_tokens'] / r['seconds']:,.0f}",
            f"{100 * s['prefix_cache_hits'] / max(s['prefix_cache_queries'], 1):.0f}%"]


def text(r):
    q = r["requests"]
    food = [x for x in q if x["category"] == "食品"]
    rate = lambda bad, base: f"{100 * sum(1 for x in base if bad(x)) / len(base):.0f}%"
    return [len(q), f"{sum(x['output'] for x in q) / len(q):.0f}", rate(lambda x: x["finish"] == "length", q),
            rate(lambda x: re.search("[0-9]円|価格|値段", x["text"]), q), rate(lambda x: x["title"] not in x["text"], q),
            rate(lambda x: ALLERGY not in x["text"], food)]


HEAD = {speed: ["利用者", "件数", "TTFT", "95%", "TPOT", "95%", "全体95%", "出力/秒", "再利用"],
        text: ["件数", "平均の長さ", "途中で切れた", "価格を書いた", "商品名がない", "食品の表示なし"]}


def width(s):
    return sum(2 if unicodedata.east_asian_width(c) in "FWA" else 1 for c in s)


def show(rows):
    """全角の文字の幅を考えて、列をそろえて表示する。"""
    widths = [max(width(row[i]) for row in rows) for i in range(len(rows[0]))]
    for name, *cells in rows:
        print("  ".join([name + " " * (widths[0] - width(name))] + [" " * (w - width(c)) + c for c, w in zip(cells, widths[1:])]))


if __name__ == "__main__":
    args = sys.argv[1:]
    kind = text if args[0] == "--text" else speed
    names = [a for a in args if not a.startswith("--")]
    rows = [["設定", *HEAD[kind]]]
    for name in names:
        r = json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))
        rows.append([name.rsplit("-", 1)[0], *map(str, kind(r))])
    show(rows)
