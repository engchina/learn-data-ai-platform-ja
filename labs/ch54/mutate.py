#!/usr/bin/env python3
"""第54章：sales.py を一か所ずつわざと壊し、テストが気付くかを見る

    python3 labs/ch54/mutate.py <sales.py のあるディレクトリー>

元のディレクトリーは変えない。書き換える文が見つからないものは「試せない」と出す。
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ADD = " ON CONFLICT DO UPDATE SET orders = orders + excluded.orders, amount = amount + excluded.amount"
BREAKS = [
    ("取消しの注文を数える", [('"paid"', '"cancelled"')]),
    ("日でなく月で分ける", [('["ordered_at"][:10]', '["ordered_at"][:7]')]),
    ("入れ替えずに足し込む", [('db.execute("DELETE FROM daily_sales WHERE day = ?", (day,))', "pass"),
                              ('VALUES (?, ?, ?, ?)"', f'VALUES (?, ?, ?, ?){ADD}"')]),
    ("送る処理の失敗を見ない", [("check=True", "check=False")]),
]


def passes(d):
    return subprocess.run([sys.executable, "-m", "unittest"], cwd=d, capture_output=True).returncode == 0


src = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as t:
    d = Path(t) / "copy"
    shutil.copytree(src, d, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.db", "outbox"))
    code = (d / "sales.py").read_text(encoding="utf-8")
    if not passes(d):
        sys.exit("壊す前から、テストが落ちています")
    missed = 0
    for title, swaps in BREAKS:
        broken = code
        for old, new in swaps:
            broken = broken.replace(old, new) if old in broken else ""
        if not broken:
            print(f"試せない  {title}")
            continue
        (d / "sales.py").write_text(broken, encoding="utf-8")
        shutil.rmtree(d / "__pycache__", ignore_errors=True)
        survived = passes(d)
        missed += survived
        print(f"{'見逃した' if survived else '気付いた'}  {title}")
sys.exit(1 if missed else 0)
