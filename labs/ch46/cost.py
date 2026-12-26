#!/usr/bin/env python3
"""load.py の結果と price.json の単価から、100 万トークンあたりの費用を計算する。

    python3 labs/ch46/cost.py base-16 int8-16
    python3 labs/ch46/cost.py --per-hour 150 base-16    # 借りる GPU の 1 時間の値段（円）で計算する

price.json の値は、どれも計算の例に使う仮の値。自分の値に書き換えて使う。
"""
import argparse
import json
from pathlib import Path

from table import RESULTS, show

PRICE = json.loads((Path(__file__).resolve().parent / "price.json").read_text(encoding="utf-8"))


def per_hour(gpu_watts):
    """1 時間の費用 = 端末の値段 ÷ 動かす時間の合計 + 電力 × 電気の単価"""
    machine, years, hours, _, other, yen = PRICE.values()
    return machine / (years * 365 * hours) + (gpu_watts + other) / 1000 * yen


def per_million(yen_per_hour, tokens_per_second):
    """100 万トークンあたり = 1 時間の費用 ÷ 1 時間に書くトークン × 100 万"""
    return yen_per_hour / (tokens_per_second * 3600) * 1_000_000


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("names", nargs="+")
    p.add_argument("--per-hour", type=float)
    a = p.parse_args()
    busy = PRICE["動かす時間のうち、処理している割合"]
    rows = [["設定", "利用者", "出力/秒", "GPU の W", "円/時", "円/100万トークン", "円/1,000件"]]
    for name in a.names:
        r = json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))
        hour = a.per_hour or per_hour(r["watts"])
        speed = r["server"]["generation_tokens"] / r["seconds"] * busy
        million = per_million(hour, speed)
        length = sum(x["output"] for x in r["requests"]) / len(r["requests"])
        rows.append([name.rsplit("-", 1)[0], str(r["users"]), f"{speed:,.0f}", f"{r['watts']:.0f}", f"{hour:.2f}",
                     f"{million:.2f}", f"{million * length / 1000:.3f}"])
    show(rows)
