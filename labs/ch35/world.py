"""試すための小さな世界：DAG と実行を DB に入れ、スケジューラーが選ぶ処理だけを動かす。"""
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

os.environ.setdefault("AIRFLOW__CORE__LOAD_EXAMPLES", "False")

from airflow import settings  # noqa: E402
from airflow._shared.logging import configure_logging  # noqa: E402
from airflow.jobs.job import Job  # noqa: E402
from airflow.jobs.scheduler_job_runner import SchedulerJobRunner  # noqa: E402
from airflow.providers.standard.operators.empty import EmptyOperator  # noqa: E402
from airflow.sdk import DAG, AsyncCallback, DeadlineAlert, DeadlineReference  # noqa: E402
from airflow.utils.state import DagRunState, TaskInstanceState  # noqa: E402
from airflow.utils.types import DagRunTriggeredByType, DagRunType  # noqa: E402
from tests_common.test_utils.dag import sync_dag_to_db  # noqa: E402
from tests_common.test_utils.mock_executor import MockExecutor  # noqa: E402

configure_logging(log_level="ERROR")
JST = ZoneInfo("Asia/Tokyo")


def make_dag(dag_id, tasks, due=None, **options):
    """並列に動くタスクだけの DAG。due は、実行の論理日時から締切までの時間"""
    deadline = due and DeadlineAlert(reference=DeadlineReference.DAGRUN_LOGICAL_DATE, interval=due,
                                     callback=AsyncCallback("shiosai.notify"))
    with DAG(dag_id, schedule=None, start_date=datetime(2025, 1, 1, tzinfo=JST), deadline=deadline,
             is_paused_upon_creation=False) as dag:
        for i in range(tasks):
            EmptyOperator(task_id=f"t{i:03}", on_execute_callback=print, **options)
    return dag


def new_run(dag, day, session, state=DagRunState.RUNNING):
    return dag.create_dagrun(
        run_id=f"scheduled__{day:%Y-%m-%dT%H}", logical_date=day, data_interval=(day, day), run_after=day,
        run_type=DagRunType.SCHEDULED, triggered_by=DagRunTriggeredByType.TEST, state=state, session=session)


def add_run(dag, day, session, state=DagRunState.RUNNING):
    """実行を一つ作り、すべてのタスクを「選ばれるのを待つ」状態にする（終わった実行なら、成功にする）"""
    run = new_run(dag, day, session, state)
    for ti in run.task_instances:
        ti.state = TaskInstanceState.SCHEDULED if state == DagRunState.RUNNING else TaskInstanceState.SUCCESS
    session.flush()


def scheduler(slots=32):
    return SchedulerJobRunner(job=Job(), executors=[MockExecutor(parallelism=slots)])


def select_tasks(runner, session, max_tis=16):
    """critical section の、枠を調べて選ぶところまでを、1 回動かす"""
    pools, limit, starved = runner._acquire_pool_capacity(max_tis, session=session)
    return runner._select_task_instances_to_queue(limit, pools, starved, session=session) if limit else []
