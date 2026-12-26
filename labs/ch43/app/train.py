"""第43章：Ray Train で、売れやすさのモデルを学習する。Ray のクラスターの中で動かす

    python train.py --name <実行の名前> [--workers 4] [--width 512] [--epochs 6] …
"""
import argparse
import tempfile
import time

import mlflow
import ray
import torch
from ray import train
from ray.train.torch import TorchTrainer, prepare_model

import features as f
import model as m
import store


def work(config):
    """どのワーカーも、これを動かす。計算する行だけが違う"""
    me = train.get_context()
    rank, world = me.get_world_rank(), me.get_world_size()
    x, y = store.load("train")
    net = prepare_model(m.build(config, x))     # 分散の学習用に包む
    optimizer = torch.optim.AdamW(net.parameters(), lr=config["lr"])
    first = 0
    if saved := train.get_checkpoint():         # 続きがあれば、そこから
        with saved.as_directory() as folder:
            state = torch.load(f"{folder}/state.pt")
        plain(net).load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        first = state["epoch"] + 1
    if rank == 0:
        valid = store.load("valid")
        say(f"{first + 1} 回目から始めます（ワーカー {world}）")
    for number in range(first, config["epochs"]):
        done = m.epoch(net, optimizer, x, y,
                       config, number, rank, world)
        with tempfile.TemporaryDirectory() as folder:
            checkpoint = None
            if rank == 0:                       # 記録と保存は、一人だけ
                done |= {f"valid_{k}": v for k, v
                         in m.score(plain(net), *valid).items()}
                mlflow.log_metrics(done, step=number + 1,
                                   run_id=config["run_id"])
                torch.save({"model": plain(net).state_dict(),
                            "optimizer": optimizer.state_dict(),
                            "epoch": number}, f"{folder}/state.pt")
                checkpoint = train.Checkpoint.from_directory(folder)
                say(f"{number + 1:>2} 回目  {done['seconds']:4.1f} 秒"
                    f"  損失 {done['valid_loss']:.4f}"
                    f"  AUC {done['valid_auc']:.4f}")
            train.report(done, checkpoint=checkpoint)
    if rank == 0:
        test = {f"test_{k}": v for k, v
                in m.score(plain(net), *store.load("test")).items()}
        say(f"評価     損失 {test['test_loss']:.6f}"
            f"  AUC {test['test_auc']:.6f}")
        with mlflow.start_run(run_id=config["run_id"]):
            mlflow.log_metrics(test)
            mlflow.pytorch.log_model(m.Scorer(plain(net)).eval(),
                                     name="model",
                                     input_example=x[:2].numpy())


def say(text):
    print(f"{time.strftime('%T')}  {text}", flush=True)


def plain(net):
    """分散の包みを外す"""
    return getattr(net, "module", net)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    for key, value in {"workers": 4, "width": 512, "depth": 4, "batch": 8192, "epochs": 6, "seed": 0}.items():
        p.add_argument(f"--{key}", type=int, default=value)
    p.add_argument("--lr", type=float, default=0.0003)
    config = vars(p.parse_args())
    mlflow.set_experiment("sold-next-7d")
    tags = {"features": f.VERSION, "code": store.CODE}
    with mlflow.start_run(run_name=config["name"], tags=tags) as run:
        mlflow.log_params(config)
        started = time.perf_counter()
        TorchTrainer(
            work, train_loop_config=config | {"run_id": run.info.run_id},
            scaling_config=train.ScalingConfig(num_workers=config["workers"], resources_per_worker={"CPU": 1}),
            run_config=train.RunConfig(
                name=run.info.run_id, storage_filesystem=store.files(),
                storage_path=f"{store.BUCKET}/ray",
                checkpoint_config=train.CheckpointConfig(num_to_keep=2),
                failure_config=train.FailureConfig(max_failures=3)),
        ).fit()
        mlflow.log_metric("total_seconds", time.perf_counter() - started)
    say(f"終わり：{time.perf_counter() - started:.0f} 秒")
