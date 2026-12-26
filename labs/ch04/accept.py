#!/usr/bin/env python3
"""第4章：logcheck の結果を、エージェントに渡していない正解（answers.json）と照らす。

    python3 labs/ch04/accept.py [~/shiosai-tools]
"""
import json
import subprocess
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data/out/small"
tools = Path(sys.argv[1] if len(sys.argv) > 1 else "~/shiosai-tools").expanduser()
answers = json.loads((DATA / "answers.json").read_text(encoding="utf-8"))
bad = 0
for name in ("clicks", "order_events"):
    a = answers[name]
    want = {"lines": a["lines"], "broken": 0, "events": a["unique"], "duplicates": a["duplicates"],
            "late": a["late"]["at_least_1min"], "max_delay_ms": a["late"]["max_ms"]}
    p = subprocess.run([sys.executable, str(tools / "logcheck.py"), str(DATA / name)], capture_output=True, text=True)
    try:
        got = json.loads(p.stdout)
    except ValueError:
        got = {}
    for key, value in want.items():
        ok = got.get(key) == value
        bad += not ok
        print(f"{'OK' if ok else 'NG'}  {name}.{key}：{got.get(key)}" + ("" if ok else f"（正解は {value}）"))
    if p.returncode != 0:
        bad += 1
        print(f"NG  {name}：終了コード {p.returncode}  {p.stderr.strip()[-200:]}")
print("すべて一致しました" if not bad else f"{bad} 件が一致しません")
sys.exit(bool(bad))
