"""スケジューラーの一回りを動かし、タスクの状態が変わるまでに通った主な関数を、呼ばれた順に表示する。"""
import linecache
import os
import sys
from datetime import datetime

os.environ["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"] = f"sqlite:///{os.environ['AIRFLOW_HOME']}/compare.db"

from sqlalchemy import select  # noqa: E402
from world import JST, make_dag, new_run, scheduler, settings, sync_dag_to_db  # noqa: E402

from airflow.models.taskinstance import TaskInstance  # noqa: E402
from airflow.utils.db import resetdb  # noqa: E402

NAMES = """insert_mapping get_weight _do_scheduling _start_queued_dagruns _schedule_all_dag_runs
_schedule_dag_run update_state schedule_tis _critical_section_enqueue_task_instances
_acquire_pool_capacity slots_stats _select_task_instances_to_queue _build_schedulable_tis_query
_mark_task_instances_queued _enqueue_task_instances_with_queued_state queue_workload""".split()
stack = []


def watch(frame, event, _):
    code = frame.f_code
    if code.co_name not in NAMES or "airflow" not in code.co_filename:
        return
    if event == "return":
        stack.pop()
    elif event == "call":
        line = code.co_firstlineno  # 飾り（@…）が付いた関数では、その行を指すので、def の行まで進める
        while "def " not in linecache.getline(code.co_filename, line):
            line += 1
        shown = "  " * len(stack) + code.co_name
        print(f"{shown:<46}{os.path.basename(code.co_filename)}:{line}")
        stack.append(code.co_name)


def states():
    return session.scalar(select(TaskInstance.state))


resetdb()
session = settings.Session()
dag = sync_dag_to_db(make_dag("daily_gmv", 1), session=session)
print("== 実行を作る")
sys.setprofile(watch)
new_run(dag, datetime(2026, 11, 30, tzinfo=JST), session)
sys.setprofile(None)
session.commit()
print("状態：", states())
print("== スケジューラーの一回り")
runner = scheduler()
sys.setprofile(watch)
runner._do_scheduling(session)
sys.setprofile(None)
session.commit()
print("状態：", states())
