"""待っているタスクが多いときに、選ぶ処理にかかる時間を測る（PostgreSQL）。

    bench.py load                … 5 万個の待っているタスクを作る
    bench.py sql                 … 選ぶ問合せの SQL を表示する
    bench.py measure 0 3600      … deadline_priority_window の値を交互に変えて、50 回ずつ測る
"""
import os
import statistics
import sys
import time
from datetime import datetime

os.environ["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"] = os.environ["SHIOSAI_PG"]

from sqlalchemy import text  # noqa: E402
from world import JST, add_run, make_dag, scheduler, select_tasks, settings, sync_dag_to_db, timedelta  # noqa: E402

from airflow.utils.state import DagRunState  # noqa: E402

TODAY = datetime.now(JST).replace(minute=0, second=0, microsecond=0)


def load():
    from airflow.utils.db import resetdb

    resetdb()
    session = settings.Session()
    rerun = sync_dag_to_db(make_dag("rerun_orders", 100, priority_weight=5, weight_rule="absolute"), session=session)
    for back in range(500):
        add_run(rerun, TODAY - timedelta(days=back), session)
    daily = sync_dag_to_db(make_dag("daily_gmv", 10, due=timedelta(minutes=30), weight_rule="absolute"), session=session)
    for back in range(1020):  # 新しい 20 個は実行中。残りは終わっていて、締切に遅れた記録だけがある
        add_run(daily, TODAY - timedelta(hours=back), session,
                DagRunState.RUNNING if back < 20 else DagRunState.SUCCESS)
    session.execute(text("UPDATE deadline SET missed = true WHERE deadline_time < now()"))
    session.commit()
    session.execute(text("ANALYZE"))
    session.commit()
    for name, sql in {
        "待っているタスク": "SELECT count(*) FROM task_instance WHERE state = 'scheduled'",
        "締切の記録": "SELECT count(*) FROM deadline",
    }.items():
        print(f"{name}：{session.scalar(text(sql)):,}")


def runner_with(window):
    os.environ["AIRFLOW__SCHEDULER__DEADLINE_PRIORITY_WINDOW"] = str(window)
    return scheduler()


def measure(windows):
    runners, session = {w: runner_with(w) for w in windows}, settings.Session()
    times, chosen = {w: [] for w in windows}, {}
    for _ in range(55):  # 交互に動かすと、端末のほかの仕事の影響が、どの値にも同じようにかかる
        for w, runner in runners.items():
            began = time.perf_counter()
            tis = select_tasks(runner, session)
            times[w].append((time.perf_counter() - began) * 1000)
            chosen[w] = "、".join(sorted({ti.dag_id for ti in tis}))
            session.rollback()
    for w in windows:
        ms = sorted(times[w][5:])  # 初めの 5 回は、慣らしなので捨てる
        print(f"秒数 {w:>4}：中央値 {statistics.median(ms):3.0f} ms、95% が {ms[47]:3.0f} ms 以下。選んだのは {chosen[w]}")


command, *rest = sys.argv[1:]
if command == "load":
    load()
elif command == "sql":
    print(runner_with(0)._build_schedulable_tis_query(set(), set(), set(), set(), 16))
else:
    measure(rest or ["0"])
