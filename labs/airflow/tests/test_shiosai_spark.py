"""第33章：オペレーターとトリガーの単体テスト。Kubernetes は、偽物に差し替える"""
import asyncio
import json
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, MagicMock

import kubernetes
import pytest
import shiosai_spark
from airflow.sdk.exceptions import AirflowException, TaskDeferred
from shiosai_spark import SparkDriverTrigger, SparkJobOperator

Conflict = kubernetes.client.ApiException(status=409)


def ti(run_id="r1"):
    return Obj(dag_id="Daily_GMV", task_id="aggregate", run_id=run_id, map_index=-1)


def pod(phase, message=None):
    ended = Obj(state=Obj(terminated=Obj(message=message)))
    return Obj(status=Obj(phase=phase, container_statuses=[ended]))


@pytest.fixture
def core(monkeypatch):
    fake = MagicMock()
    fake.read_namespaced_pod_log.return_value = ""
    monkeypatch.setattr(SparkJobOperator, "core", fake)
    return fake


def job(**kwargs):
    return SparkJobOperator(task_id="aggregate", program="daily_gmv.py", arguments=["2026-11-30"], **kwargs)


def test_name_is_same_for_same_run():
    assert job().pod_name(ti()) == job().pod_name(ti())
    assert job().pod_name(ti()) != job().pod_name(ti("r2"))


def test_driver_goes_to_queue_without_secret_value():
    made = job(share="analysis").driver("d1")
    assert made["metadata"]["labels"]["queue"] == "root.analysis"
    assert made["spec"]["containers"][0]["args"][-2:] == ["/opt/jobs/daily_gmv.py", "2026-11-30"]
    secret = [e for e in made["spec"]["containers"][0]["env"] if e["name"] == "POLARIS_CREDENTIAL"]
    assert "value" not in secret[0]
    plain, traced = made["spec"]["containers"][0], job(lineage=True).driver("d1")["spec"]["containers"][0]
    assert traced["image"] == plain["image"] + "-lineage"                                # 第40章：関係を知らせる部品の入ったイメージ
    assert any(a.startswith("spark.extraListeners=") for a in traced["args"]) and "Listener" not in str(plain["args"])


def test_execute_submits_then_defers(core):
    with pytest.raises(TaskDeferred) as e:
        job().execute({"ti": ti()})
    core.create_namespaced_pod.assert_called_once()
    assert isinstance(e.value.trigger, SparkDriverTrigger) and e.value.method_name == "finish"


@pytest.mark.parametrize("phase", ["Pending", "Running", "Succeeded"])
def test_existing_job_is_not_submitted_twice(core, phase):
    core.create_namespaced_pod.side_effect = Conflict
    core.read_namespaced_pod.return_value = pod(phase)
    job().submit("d1")
    core.delete_namespaced_pod.assert_not_called()


def test_failed_job_is_replaced(core):
    core.create_namespaced_pod.side_effect = [Conflict, None]
    core.read_namespaced_pod.return_value = pod("Failed")
    job().submit("d1")
    core.delete_namespaced_pod.assert_called_once()
    assert core.create_namespaced_pod.call_count == 2


def test_finish_returns_result_and_cleans_up(core):
    core.read_namespaced_pod.return_value = pod("Succeeded", json.dumps({"gmv": 7}))
    assert job().finish({}, {"pod": "d1", "phase": "Succeeded"}) == {"gmv": 7}
    core.delete_namespaced_pod.assert_called_once()


def test_finish_fails_and_keeps_pod(core):
    with pytest.raises(AirflowException):
        job().finish({}, {"pod": "d1", "phase": "Failed"})
    core.delete_namespaced_pod.assert_not_called()


@pytest.fixture
def cluster(monkeypatch):
    """トリガーが使う、非同期の接続の偽物"""
    fake = AsyncMock()
    monkeypatch.setattr(shiosai_spark, "CoreApi", lambda: MagicMock(__aenter__=AsyncMock(return_value=fake), __aexit__=AsyncMock()))
    return fake


def first_event(trigger):
    async def get():
        return await anext(trigger.run())
    return asyncio.run(get())


def test_trigger_waits_until_done(cluster):
    cluster.read_namespaced_pod.side_effect = [pod("Pending"), pod("Running"), pod("Succeeded")]
    event = first_event(SparkDriverTrigger("d1", poll=0))
    assert event.payload == {"pod": "d1", "phase": "Succeeded"}
    assert cluster.read_namespaced_pod.await_count == 3


def test_trigger_reports_deleted_pod(cluster):
    cluster.read_namespaced_pod.side_effect = shiosai_spark.kubernetes_asyncio.client.ApiException(status=404)
    assert first_event(SparkDriverTrigger("d1")).payload["phase"] == "Failed"


def test_trigger_survives_moving_to_another_triggerer():
    path, kwargs = SparkDriverTrigger("d1", poll=9).serialize()
    assert path == "shiosai_spark.SparkDriverTrigger"
    assert vars(SparkDriverTrigger(**kwargs))["poll"] == 9


def test_kill_deletes_driver(cluster):
    asyncio.run(SparkDriverTrigger("d1").on_kill())
    cluster.delete_namespaced_pod.assert_awaited_once()
