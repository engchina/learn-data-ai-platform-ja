"""規則を実現する五つの方法を、同じ場面で比べる。空いている枠は二つ。

- daily_gmv    ：4 時に始まる流通総額の集計。1 タスク、重み 1、締切は 6 時
- rerun_orders ：過去の 3 日分のやり直し。重み 5
"""
import os
import sys
from datetime import datetime

os.environ["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"] = f"sqlite:///{os.environ['AIRFLOW_HOME']}/compare.db"
os.environ["AIRFLOW__CORE__PLUGINS_FOLDER"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plugins")
sys.path.append(os.environ["AIRFLOW__CORE__PLUGINS_FOLDER"])

import time_machine  # noqa: E402
from shiosai_priority import NearDeadline, Policy  # noqa: E402
from sqlalchemy import select  # noqa: E402
from world import JST, add_run, make_dag, scheduler, select_tasks, settings, sync_dag_to_db, timedelta  # noqa: E402

from airflow.models.pool import Pool  # noqa: E402
from airflow.utils.db import resetdb  # noqa: E402

TODAY = datetime(2026, 11, 30, tzinfo=JST)


def fill(session):
    """枠が埋まるまで、選ぶ処理を繰り返す（本物も、次の一回りで続きを選ぶ）。終わったら元に戻す"""
    point, runner, chosen = session.begin_nested(), scheduler(), []
    while got := select_tasks(runner, session):
        chosen += [ti.dag_id for ti in got]
    point.rollback()
    return chosen


def try_method(gmv=None, pool_slots=0, policy=None, window=0):
    """4 時に実行を作り、4 時と 5 時 10 分に選ばれるタスクと、集計のない日に選ばれる数を返す"""
    os.environ["AIRFLOW__SCHEDULER__DEADLINE_PRIORITY_WINDOW"] = str(window)
    manager = settings.get_policy_plugin_manager()
    if policy:
        manager.register(policy)
        settings.task_instance_mutation_hook.is_noop = False
    session = settings.Session()
    session.scalar(select(Pool).where(Pool.pool == "default_pool")).slots = 2 - pool_slots
    if pool_slots:
        session.add(Pool(pool="gmv", slots=pool_slots, include_deferred=False))
    chosen = {}
    with time_machine.travel(TODAY.replace(hour=4), tick=False) as clock:
        rerun = sync_dag_to_db(make_dag("rerun_orders", 1, priority_weight=5, weight_rule="absolute"), session=session)
        for back in (3, 2, 1):
            add_run(rerun, TODAY - timedelta(days=back), session)
        chosen["none"] = len(fill(session))
        options = {"weight_rule": "absolute", **(gmv or {}), **({"pool": "gmv"} if pool_slots else {})}
        daily = sync_dag_to_db(make_dag("daily_gmv", 1, due=timedelta(hours=6), **options), session=session)
        add_run(daily, TODAY, session)
        for hour, minute in ((4, 0), (5, 10)):
            clock.move_to(TODAY.replace(hour=hour, minute=minute))
            chosen[hour] = fill(session)
    session.rollback()
    session.close()
    if policy:
        manager.unregister(policy)
        settings.task_instance_mutation_hook.is_noop = True
    return chosen


METHODS = {
    "何もしない": {},
    "重みをいつも 100 に": {"gmv": {"priority_weight": 100}},
    "重みの計算を差し替える": {"gmv": {"weight_rule": NearDeadline()}},
    "cluster policy で変える": {"policy": Policy},
    "専用のプールを 1 枠": {"pool_slots": 1},
}
if "--patched" in sys.argv:
    METHODS = {"改造（締切の 60 分前から）": {"window": 3600}}

resetdb()
short = {"daily_gmv": "集計", "rerun_orders": "やり直し"}
pad = lambda s, n: s + " " * (n - sum(2 if ord(c) > 0x2E7F else 1 for c in s))  # noqa: E731
print(pad("方法", 27) + pad("4:00 に選ぶ", 19) + pad("5:10 に選ぶ", 19) + "使った枠")
for name, options in METHODS.items():
    got = try_method(**options)
    cells = ["、".join(short[d] for d in got[h]) for h in (4, 5)]
    print(pad(name, 27) + pad(cells[0], 19) + pad(cells[1], 19) + f"{got['none']}")
