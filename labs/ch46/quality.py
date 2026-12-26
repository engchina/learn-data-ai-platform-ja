#!/usr/bin/env python3
"""200 件の説明文を書かせ、機械で数えられる決まりを、どれだけ守ったかを数える。

    python3 labs/ch46/quality.py                       # rules.md で、一度だけ書かせる
    python3 labs/ch46/quality.py --rules rules-2.md --few
        決まりの文を差し替え、書いてほしくない項目（価格など）は、渡さない
    python3 labs/ch46/quality.py --rules rules-2.md --few --guard
        食品の一文はプログラムが足し、決まりを破った文は書き直させ、一件につき 3 回まで書かせる
"""
import argparse
import http.client
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import prompts
from load import ask

LABEL = "原材料とアレルギーの表示をご確認ください。"
FIXED = "写真でご確認ください"          # この言い回しは、規約で決まっているので、同じでよい
COPIED = set()                         # 例の説明文に出てくる、8 文字の並び


def remember_examples():
    for text in re.findall("^説明文：(.+)", prompts.RULES, re.M):
        for sentence in text.split("。")[1:]:            # 最初の文は、商品名なので除く
            if FIXED not in sentence:
                COPIED.update(sentence[i:i + 8] for i in range(len(sentence) - 7))


CHECKS = {
    "商品名がない": lambda row, text: row["title"] not in text,
    "価格や枚数を書いた": lambda row, text: re.search(r"[0-9０-９,]+ ?(円|枚)|価格|値段", text),
    "例の文を写した": lambda row, text: any(s in text for s in COPIED),
    "形が崩れた": lambda row, text: re.search(r"\n|：|(.{4,})\1\1", text),       # 見出しや、同じ句の繰り返し
    "食品の一文がない": lambda row, text: row["category"] == "食品" and LABEL not in text,
}


def broken(row, text):
    return [name for name, check in CHECKS.items() if check(row, text)]


def write(row, guard):
    conn = http.client.HTTPConnection("localhost", 8046, timeout=300)
    for turn in range(1, 4 if guard else 2):
        text = ask(conn, row, 256, a.few)["text"].strip()
        if guard and row["category"] == "食品" and LABEL not in text:
            text += LABEL
        if not broken(row, text):
            break
    return row, text, turn, broken(row, text)


p = argparse.ArgumentParser()
p.add_argument("--rules", default="rules.md")
p.add_argument("--few", action="store_true")
p.add_argument("--guard", action="store_true")
p.add_argument("--show", type=int, default=0, help="書かれた文も、この件数だけ表示する")
a = p.parse_args()
prompts.RULES = (Path(__file__).resolve().parent / a.rules).read_text(encoding="utf-8")
remember_examples()
with ThreadPoolExecutor(8) as pool:
    done = list(pool.map(lambda row: write(row, a.guard), prompts.listings(200)))
foods = sum(row["category"] == "食品" for row, *_ in done)
for name in CHECKS:
    print(f"{name}：{sum(name in bad for *_, bad in done)} 件" + (f"（食品 {foods} 件のうち）" if "食品" in name else ""))
print(f"すべて守った：{sum(not bad for *_, bad in done)} 件／{len(done)} 件。書かせた回数：{sum(turn for *_, turn, _ in done)} 回")
for row, text, *_ in done[: a.show]:
    print(f"- {row['title']}（{row['category']}）：{text}")
