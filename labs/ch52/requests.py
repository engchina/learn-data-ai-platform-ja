"""予約と、使った量の最大を比べる（第52章）

    requests.py [何時間分] [数]     減らせる金額の大きい順
"""
import json
import sys
from pathlib import Path

LABS = Path(__file__).parents[1]
sys.path.insert(0, str(LABS / "monitoring"))
from ask import ask, table  # noqa: E402

RATE = json.loads((LABS / "ch52/rates.json").read_text())
hours, count = (*sys.argv[1:], *["1", "12"][len(sys.argv) - 1:])
KEY = "resource, exported_namespace, exported_pod"


def read(query):
    return {(m["resource"], m["exported_namespace"], m["exported_pod"]): v[-1][1] for m, v in ask(query)}


asked = read(f"max by ({KEY}) (cost_pod_requested)")
used = read(f"max by ({KEY}) (max_over_time(cost_pod_used[{hours}h]))")
rows = []
for (what, space, pod), cpu in asked.items():
    if what == "cpu":
        memory = "memory", space, pod
        spare = max(0, cpu - used.get((what, space, pod), 0)), max(0, asked[memory] - used.get(memory, 0))
        yen = [spare[0] * RATE["cpu_core_hour"] * RATE["hours_per_month"], spare[1] * RATE["memory_gb_hour"] * RATE["hours_per_month"]]
        rows.append((sum(yen), [f"{cpu:.2f}", f"{used.get((what, space, pod), 0):.2f}", f"{asked[memory]:.2f}", f"{used.get(memory, 0):.2f}", *(f"{y:,.0f}" for y in yen), pod.replace("-taskmanager", "-tm")[:20]]))
rows.sort(key=lambda r: -r[0])
print("予約（req）と、使った量の最大（max）。右は、差の金額（円／月）")
table([["cpu req", "cpu max", "GB req", "GB max", "cpu yen", "GB yen", "pod"]] + [r[1] for r in rows[:int(count)]])
print(f"全部の差：CPU {sum(float(r[1][4].replace(',', '')) for r in rows):,.0f} 円、メモリー {sum(float(r[1][5].replace(',', '')) for r in rows):,.0f} 円")
