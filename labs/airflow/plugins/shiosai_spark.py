"""第33章：Spark のジョブ（ドライバーの Pod）を出し、終わるまで待つオペレーターとトリガー

待つ間は、トリガラーが引き受ける。タスクの Pod は、いったん終わる。
"""
import asyncio
import hashlib
import json
import re
import time

import kubernetes
import kubernetes_asyncio
from airflow.sdk import BaseOperator
from airflow.sdk.exceptions import AirflowException
from airflow.triggers.base import BaseTrigger, TriggerEvent

NAMESPACE = "lakehouse"
IMAGE = "shiosai-spark:4.1.4"
# 読んだ表と書いた表を、Marquez に知らせる設定（第40章）
LINEAGE = {
    "spark.extraListeners":
        "io.openlineage.spark.agent.OpenLineageSparkListener",
    "spark.openlineage.transport.type": "http",
    "spark.openlineage.transport.url": "http://marquez.lineage:5000",
    "spark.openlineage.namespace": "shiosai",
    # 表の名前から、置き場所の始めの部分を除く。mart/daily_gmv の形になる
    "spark.openlineage.dataset.removePath.pattern": "^(?<remove>warehouse/).*",
}
DONE = ("Succeeded", "Failed")
NOISE = re.compile(r"\d\d/\d\d/\d\d |WARNING|Using |Setting Spark|\s*$")      # Spark 自身のログ


class SparkDriverTrigger(BaseTrigger):
    """ドライバーの Pod が終わるまで、トリガラーの中で待つ"""

    def __init__(self, pod, poll=5):
        super().__init__()
        self.pod, self.poll = pod, poll

    def serialize(self):
        """DB に残す形。別のトリガラーでも、ここから作り直せる"""
        return ("shiosai_spark.SparkDriverTrigger",
                {"pod": self.pod, "poll": self.poll})

    async def run(self):
        async with CoreApi() as core:
            while (phase := await self._phase(core)) not in DONE:
                await asyncio.sleep(self.poll)   # 間に、ほかが動く
        yield TriggerEvent({"pod": self.pod, "phase": phase})

    async def on_kill(self):
        """人がタスクを止めたとき。Spark のジョブも止める"""
        async with CoreApi() as core:
            await core.delete_namespaced_pod(self.pod, NAMESPACE)

    async def _phase(self, core):
        try:
            return (await core.read_namespaced_pod(self.pod, NAMESPACE)).status.phase
        except kubernetes_asyncio.client.ApiException as e:
            if e.status == 404:      # だれかが消した
                return "Failed"
            raise


class CoreApi:
    """kubernetes_asyncio の接続を、開いて閉じる"""

    async def __aenter__(self):
        kubernetes_asyncio.config.load_incluster_config()
        self.client = kubernetes_asyncio.client.ApiClient()
        return kubernetes_asyncio.client.CoreV1Api(self.client)

    async def __aexit__(self, *_):
        await self.client.close()


class SparkJobOperator(BaseOperator):
    """labs/airflow/jobs/ のプログラムを、Kubernetes の Spark で動かす

    program      jobs/ のファイルの名前
    arguments    プログラムに渡す引数。{{ }} を書ける
    share        YuniKorn のキュー（batch か analysis）
    executors    計算する係の数
    deferrable   False にすると、タスクの Pod の中で待つ（比べるため）
    lineage      True にすると、読んだ表と書いた表を Marquez に知らせる
    """

    template_fields = ("arguments",)

    def __init__(self, *, program, arguments=(), share="batch", executors=1, deferrable=True, poll=5, lineage=False, **kwargs):
        super().__init__(**kwargs)
        self.program, self.arguments, self.share = program, list(arguments), share
        self.executors, self.deferrable, self.poll = executors, deferrable, poll
        self.lineage = lineage

    def execute(self, context):
        name = self.pod_name(context["ti"])
        self.submit(name)
        if self.deferrable:              # ここで、タスクの Pod は終わる
            self.defer(trigger=SparkDriverTrigger(name, self.poll),
                       method_name="finish")
        while (phase := self.phase(name)) not in DONE:
            time.sleep(self.poll)
        return self.finish(context, {"pod": name, "phase": phase})

    def finish(self, context, event):
        """待ち終わった後に、新しいタスクの Pod で呼ばれる"""
        name = event["pod"]
        ok = event["phase"] == "Succeeded"
        for line in self.log_lines(name):
            if not ok or not NOISE.match(line):
                print(line)
        if not ok:                       # 失敗した Pod は、調べるために残す
            raise AirflowException(f"Spark のジョブ {name} が失敗しました")
        status = self.core.read_namespaced_pod(name, NAMESPACE).status
        message = status.container_statuses[0].state.terminated.message
        self.core.delete_namespaced_pod(name, NAMESPACE)
        return json.loads(message) if message else None

    def phase(self, name):
        return self.core.read_namespaced_pod(name, NAMESPACE).status.phase

    def log_lines(self, name):
        return self.core.read_namespaced_pod_log(name, NAMESPACE, tail_lines=300).splitlines()

    def on_kill(self):
        """deferrable=False で待っている間に止められたとき"""
        if name := getattr(self, "_pod", None):
            self.core.delete_namespaced_pod(name, NAMESPACE)

    def pod_name(self, ti):
        """同じ実行の同じタスクなら、いつも同じ名前。二重に出さないための目印になる"""
        key = f"{ti.dag_id} {ti.task_id} {ti.run_id} {ti.map_index}"
        head = re.sub(r"[^a-z0-9]+", "-", ti.dag_id.lower())[:40].strip("-")
        return f"{head}-{hashlib.sha256(key.encode()).hexdigest()[:10]}"

    def submit(self, name):
        self._pod = name
        try:
            self.core.create_namespaced_pod(NAMESPACE, self.driver(name))
            print(f"ドライバー {name} を出しました")
        except kubernetes.client.ApiException as e:
            if e.status != 409:
                raise
            phase = self.phase(name)
            if phase != "Failed":    # 前の回が出したジョブが、まだある
                print(f"ドライバー {name} は、もうあります（{phase}）。続きを待ちます")
                return
            self.core.delete_namespaced_pod(name, NAMESPACE, grace_period_seconds=0)
            self.submit(name)

    @property
    def core(self):
        kubernetes.config.load_incluster_config()
        return kubernetes.client.CoreV1Api()

    def driver(self, name):
        """ドライバーの Pod の形。係の Pod は、ドライバーが自分で作る"""
        queue = f"root.{self.share}"
        conf = {
            "spark.app.id": name, "spark.app.name": self.dag_id, "spark.driver.host": "$(POD_IP)",
            "spark.kubernetes.driver.pod.name": name, "spark.executor.instances": self.executors,
            "spark.kubernetes.executor.label.queue": queue,
            "spark.kubernetes.executor.annotation.yunikorn.apache.org/app-id": name,
        }
        if self.lineage:
            conf |= LINEAGE | {"spark.openlineage.appName": f"{self.dag_id}.{self.task_id}"}
        return {
            "metadata": {
                "name": name,
                "labels": {"spark-role": "driver", "queue": queue, "made-by": "airflow"},
                "annotations": {"yunikorn.apache.org/app-id": name, "prometheus.io/scrape": "true", "prometheus.io/port": "4040",
                                "prometheus.io/path": "/metrics/executors/prometheus"},
            },
            "spec": {
                "serviceAccountName": "spark", "schedulerName": "yunikorn", "restartPolicy": "Never",
                "volumes": [{"name": "jobs", "configMap": {"name": "airflow-jobs"}}],
                "containers": [{
                    "name": "driver", "image": IMAGE + ("-lineage" if self.lineage else ""), "command": ["/opt/spark/bin/spark-submit"],
                    "args": ["--properties-file", "/opt/jobs/spark.conf",
                             *(x for k, v in conf.items() for x in ("--conf", f"{k}={v}")),
                             "--py-files", "/opt/jobs/lake.py", f"/opt/jobs/{self.program}", *map(str, self.arguments)],
                    "env": [
                        {"name": "POD_IP", "valueFrom": {"fieldRef": {"fieldPath": "status.podIP"}}},
                        {"name": "POLARIS_CREDENTIAL", "valueFrom": {"secretKeyRef": {"name": "polaris-spark", "key": "credential"}}},
                        {"name": "AWS_REGION", "value": "us-east-1"}, {"name": "TZ", "value": "Asia/Tokyo"},
                    ],
                    "resources": {"requests": {"cpu": "1", "memory": "1408Mi"}, "limits": {"memory": "1408Mi"}},
                    "volumeMounts": [{"name": "jobs", "mountPath": "/opt/jobs"}],
                }],
            },
        }
