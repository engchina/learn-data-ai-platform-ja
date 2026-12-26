"""仕様から、Airflow の DAG と、Spark のプログラムに渡す計画を作る"""
import json

from .model import HERE, ordered
from .sql import create, select

AIRFLOW = HERE.parent / "airflow"
HEAD = '''"""仕様（labs/dataspec/specs/）から作ったファイル。直すのは仕様のほう

作り直す：labs/dataspec/ds.sh build
"""
from datetime import datetime, timedelta

from airflow.sdk import DAG, Asset, CronPartitionTimetable, Param
from shiosai_spark import SparkJobOperator

SPACE = "@SPACE@"


def make(owner, *names):
    """names を続けて作るジョブ。タスクの名前は、先頭のもの"""
    return SparkJobOperator(
        task_id=names[0], owner=owner, pool="datasets", program="dataset.py",
        arguments=[",".join(names),
                   "{{ params.period or dag_run.partition_key }}"],
        outlets=[Asset(name=f"{SPACE}.{name}",
                       uri=f"iceberg://shiosai/{SPACE}/{name}")
                 for name in names],
        execution_timeout=timedelta(minutes=30))


with DAG(
    "datasets",
    # 毎朝 4 時半に、前の日の分を動かす
    schedule=CronPartitionTimetable(
        "30 4 * * *", timezone="Asia/Tokyo",
        run_offset=-1, key_format="%Y-%m-%d"),
    start_date=datetime(2026, 9, 1),
    end_date=datetime(2026, 12, 2),      # 本書の注文は 11 月 30 日まで
    catchup=False,
    max_active_runs=1,                   # 月の表を、二つの日が同時に作り直さない
    params={"period": Param(             # 過去の分をまとめて作り直すときの期間
        None, type=["null", "string"], description="年-月-日/年-月-日")},
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["データセット"],
):
'''


def checks(spec):
    """公開する前の検査。軸が空の行は、仕様に書かなくても必ず調べる"""
    keys = [n for n, c in spec.columns.items() if c.how[0] in ("key", "month")]
    return {f"{k} が空でない": f"{k} IS NOT NULL" for k in keys} | spec.checks


def plan(specs, tables, audit=False):
    """Spark のプログラム（labs/airflow/jobs/dataset.py）が読む計画"""
    return {n: {"table": tables[n].table, "partition": specs[n].partition,
                "monthly": bool(specs[n].partition) and specs[n].columns[specs[n].partition].how[0] == "month",
                "create": create(specs[n], tables), "sql": select(specs[n], tables)}
            | ({"checks": checks(specs[n])} if audit else {}) for n in ordered(specs)}


def bundles(specs):
    """一つのデータセットだけから作るものを、その元と同じジョブに入れる。{先頭: [先頭, …]}"""
    first, groups = {}, {}
    for n in ordered(specs):
        before = [i for i in specs[n].inputs if i in specs]
        first[n] = first[before[0]] if len(before) == 1 else n
        groups.setdefault(first[n], []).append(n)
    return groups


def dag(specs, space="mart", groups=None, lineage=False):
    groups = groups or {n: [n] for n in ordered(specs)}
    body, arrows, home = [], [], {n: g for g, names in groups.items() for n in names}
    for g, names in groups.items():
        text = f'    {g} = make("{specs[g].owner}", ' + ", ".join(f'"{n}"' for n in names) + ")"
        body.append(text if len(text) < 80 else text.replace(', "', ',\n        "'))
        before = sorted({home[i] for n in names for i in specs[n].inputs if i in specs} - {g})
        if before:
            arrows.append(f"    {before[0] if len(before) == 1 else '[' + ', '.join(before) + ']'} >> {g}")
    head = HEAD.replace('program="dataset.py",', 'program="dataset.py",\n        lineage=True,') if lineage else HEAD
    return head.replace("@SPACE@", space) + "\n".join(body + arrows) + "\n"


def write(specs, tables, space, bundle=False, audit=False, lineage=False):
    for path, text in ((AIRFLOW / "jobs/datasets.json", json.dumps(plan(specs, tables, audit), ensure_ascii=False, indent=1) + "\n"),
                       (AIRFLOW / "dags/datasets.py", dag(specs, space, bundles(specs) if bundle else None, lineage))):
        path.write_text(text)
        print(f"{path.relative_to(HERE.parents[1])}：{len(text.splitlines())} 行")
