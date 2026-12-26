"""問いを回答のサービスに投げて採点する：evaluate.py <種類,…> [relations=false] < 問いの一覧

探せた：要る規約と、関係の答えが、根拠の中にある
合った：答えに正解が入っている。答えのない問いでは「分からない」と言った
根拠：  挙げた根拠の中に正解があり、答えの中の数字が、すべてその根拠にある
"""
import json
import re
import sys

import httpx

KINDS = {"document": "規約だけ", "graph": "関係だけ", "both": "規約と関係", "nothing": "答えがない"}
wanted, options = sys.argv[1].split(","), {k: v == "true" for k, v in (a.split("=") for a in sys.argv[2:])}


def plain(text):
    return str(text).replace(",", "")


def has(truth, text):
    if number := re.match(r"\d+", plain(truth)):      # 数字の正解は、単位を除いて比べる
        truth = number[0]
    return re.search(rf"(?<!\d){re.escape(plain(truth))}(?!\d)", plain(text)) is not None


totals = {}
for x in (x for x in json.load(sys.stdin) if x["needs"] in wanted):
    r = httpx.post("http://answer:8000/answer", json={"question": x["question"], **options}, timeout=300).raise_for_status().json()
    if x["needs"] == "nothing":
        scores = {"合った": "分からない" in r["answer"]}
    else:
        evidence, cited = r["evidence"], " ".join(r["evidence"].get(i, "") for i in r["sources"])
        found = all(p in evidence for p in x.get("policies", []))
        if x["needs"] != "document":
            found = found and has(x["answer"], evidence.get("R1", ""))
        scores = {"探せた": found, "合った": has(x["answer"], r["answer"]),
                  "根拠": has(x["answer"], cited) and all(has(n, cited) for n in re.findall(r"\d+", plain(r["answer"])))}
    total = totals.setdefault(x["needs"], {"問い": 0, "秒": 0})
    total["問い"] += 1
    total["秒"] += r["seconds"]
    for k, v in scores.items():
        total[k] = total.get(k, 0) + v
    marks = "".join("－" if k not in scores else "○" if scores[k] else "×" for k in ("探せた", "合った", "根拠"))
    print(f"{marks}  {x['question'][:19]}…  {r['answer'][:10]}（{'、'.join(r['sources'])}）", flush=True)
print("種類        問い  探せた  合った  根拠  平均の秒数")
for k, t in totals.items():
    print(f"{KINDS[k]:<{10 - len(KINDS[k])}}  {t['問い']:>4}  {t.get('探せた', '-'):>6}  {t['合った']:>6}  {t.get('根拠', '-'):>4}  {t['秒'] / t['問い']:>10.1f}")
