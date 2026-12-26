"""第40章：mart の表の合計と、main の指すスナップショットを控えて、比べる

    python3 labs/ch40/state.py save 前          控える
    python3 labs/ch40/state.py show 前 誤り 後  並べて比べる
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "labs/monitoring"))
from ask import table  # noqa: E402

plans = json.loads((ROOT / "labs/airflow/jobs/datasets.json").read_text())
file = lambda name: ROOT / f"data/out/ch40/state-{name}.json"


def value(plan):
    """最後の合計の列。表の作り方の文から拾う"""
    return re.findall(r"(\w+) bigint", plan["create"])[-1]


command, *names = sys.argv[1:]
if command == "save":
    sql = " UNION ALL ".join(
        f"SELECT '{n}', (SELECT sum({value(p)}) FROM {p['table']}), "
        f"(SELECT snapshot_id FROM {p['table']}.refs WHERE name = 'main')" for n, p in plans.items())
    out = subprocess.run([ROOT / "labs/lakehouse/sql.sh", sql], capture_output=True, text=True, check=True).stdout
    found = {r[0]: r[1:] for r in (line.split() for line in out.splitlines()[1:])}
    file(names[0]).parent.mkdir(exist_ok=True)
    file(names[0]).write_text(json.dumps(found))
    print(f"{names[0]}：{len(found)} 個の表を控えました")
else:
    states = [json.loads(file(n).read_text()) for n in names]
    rows = [["データセット", *names, "表の更新"]]
    for n in plans:
        kept = states[-1][n][1] == states[-2][n][1]
        rows.append([n, *(f"{int(s[n][0]):,}" for s in states), "なし" if kept else "あり"])
    table(rows)
