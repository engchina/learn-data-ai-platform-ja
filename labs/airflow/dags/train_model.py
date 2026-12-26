"""第44章：学習データを検査し、学習し、評価し、基準を満たしたモデルだけを登録する"""
import hashlib
from datetime import timedelta

import kubernetes
from airflow.providers.cncf.kubernetes.operators.pod import (
    KubernetesPodOperator)
from airflow.sdk import DAG, Param, task
from kubernetes.client import (
    V1ConfigMapVolumeSource, V1EnvVar, V1EnvVarSource,
    V1ResourceRequirements, V1SecretKeySelector, V1Volume, V1VolumeMount)

SPACE = "ml"
MLFLOW = "http://mlflow:5000"
KIND = {"group": "trainer.kubeflow.org", "version": "v1alpha1",
        "namespace": SPACE, "plural": "trainjobs"}
KEY = "{{ run_id }}"          # 実行の名前。どのタスクも、これで記録を探す
DATA = "{{ params.data }}"


def secret(name, key):
    return V1EnvVar(name=name, value_from=V1EnvVarSource(
        secret_key_ref=V1SecretKeySelector(name="rustfs-mlops", key=key)))


def program(step, *args, **kwargs):
    """pipeline.py の仕事を一つ、名前空間 ml の Pod で動かす"""
    return KubernetesPodOperator(
        task_id=step, name=f"train-{step}", namespace=SPACE,
        image="shiosai-ml:1", in_cluster=True,
        cmds=["python", "/app/pipeline.py", step], arguments=list(args),
        env_vars=[
            V1EnvVar(name="MLFLOW_TRACKING_URI", value=MLFLOW),
            secret("S3_ACCESS", "access"), secret("S3_SECRET", "secret")],
        volumes=[V1Volume(name="code", config_map=V1ConfigMapVolumeSource(
            name="ml-code"))],
        volume_mounts=[V1VolumeMount(name="code", mount_path="/app")],
        container_resources=V1ResourceRequirements(
            requests={"cpu": "500m", "memory": "768Mi"},
            limits={"memory": "2Gi"}),
        automount_service_account_token=False,
        deferrable=True, poll_interval=5,       # 待つのは、トリガラー
        on_finish_action="delete_succeeded_pod", **kwargs)


def trainjobs():
    kubernetes.config.load_incluster_config()
    return kubernetes.client.CustomObjectsApi()


with DAG(
    "train_model",
    schedule=None,                       # 人が、条件を選んで動かす
    max_active_runs=1,
    params={
        "data": Param("training", type="string", pattern="^[a-z]+$"),
        "depth": Param(2, type="integer", minimum=0, maximum=6),
        "width": Param(64, type="integer", minimum=8, maximum=1024),
        "lr": Param(0.001, type="number", exclusiveMinimum=0),
        "epochs": Param(12, type="integer", minimum=1, maximum=50)},
    default_args={"retries": 1, "retry_delay": timedelta(seconds=30)},
    tags=["第44章"],
):
    @task
    def train(params=None, run_id=None):
        """学習ジョブを頼む。同じ実行なら、同じ名前になる"""
        name = "train-" + hashlib.sha256(run_id.encode()).hexdigest()[:10]
        args = ["--key", run_id, *(str(x) for k, v in params.items()
                                   for x in (f"--{k}", v))]
        body = {
            "apiVersion": "trainer.kubeflow.org/v1alpha1",
            "kind": "TrainJob", "metadata": {"name": name},
            "spec": {
                "runtimeRef": {"name": "shiosai-torch",
                               "kind": "TrainingRuntime"},
                "activeDeadlineSeconds": 900,
                "trainer": {"command": ["torchrun", "/app/job.py"],
                            "args": args}}}
        try:
            trainjobs().create_namespaced_custom_object(**KIND, body=body)
            print(f"学習ジョブ {name} を頼みました")
        except kubernetes.client.ApiException as e:
            if e.status != 409:
                raise
            print(f"学習ジョブ {name} は、もうあります")
        return name

    @task.sensor(mode="reschedule", poke_interval=15, timeout=1200)
    def wait(name):
        """終わるまで待つ。待つ間は、Pod を持たない"""
        job = trainjobs().get_namespaced_custom_object(**KIND, name=name)
        now = {c["type"]: c for c in job.get("status", {}).get(
            "conditions", []) if c["status"] == "True"}
        if "Failed" in now:
            raise RuntimeError(now["Failed"].get("message", "失敗"))
        return "Complete" in now

    checked = program("check", "--data", DATA, retries=0)
    job = train()
    finished = wait(job)
    evaluated = program("evaluate", "--key", KEY, "--data", DATA)
    # 基準に届かないときは、失敗ではなく、スキップにする
    judged = program("judge", "--key", KEY, skip_on_exit_code=99)
    registered = program("register", "--key", KEY)
    checked >> job
    finished >> evaluated >> judged >> registered
