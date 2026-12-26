"""第44章：DAG train_model の、一つの実行のタスクの状態と、タスクが書いた行を表示する

    python3 labs/ch44/log.py <実行の名前> [タスク…]
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "airflow"))
import api  # noqa: E402

TASKS = ["check", "train", "wait", "evaluate", "judge", "register"]
OTHER = re.compile(r"\d{4}/|None$|failed to create fsnotify")     # 部品が書いた行


def lines(call, run, task):
    """タスク自身の print と、仕事の Pod が書いた行"""
    for line in api.log(call, "train_model", task, run):
        text = str(line.get("event", ""))
        found = re.match(r"\[base\] (?:logs: )?(.*)", text, re.S)
        if found or line.get("logger") == "task.stdout":
            for one in (found[1] if found else text).splitlines():
                if one and not OTHER.match(one):
                    yield one


if __name__ == "__main__":
    run, *tasks = sys.argv[1:]
    with api.session() as call:
        found = call("GET", f"/dags/train_model/dagRuns/{run}/taskInstances")
        state = {t["task_id"]: t["state"] for t in found["task_instances"]}
        for task in tasks or TASKS:
            print(f"{task}（{state[task]}）")
            if state[task] != "upstream_failed":
                for line in lines(call, run, task):
                    print("  " + line)
