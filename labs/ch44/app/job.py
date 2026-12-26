"""第44章：Kubeflow Trainer の学習ジョブ。torchrun から、Pod ごとに一つずつ動く。学習の中身は、第43章と同じ model.py"""
import argparse

import torch
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel

import features as f
import model as m
import store


def run(config):
    dist.init_process_group("gloo")    # 宛先は、環境変数から読む
    rank, world = dist.get_rank(), dist.get_world_size()
    x, y = store.load("train", config["data"])
    net = DistributedDataParallel(m.build(config, x))
    optimizer = torch.optim.AdamW(net.parameters(), lr=config["lr"])
    history = []
    for number in range(config["epochs"]):
        history.append(m.epoch(net, optimizer, x, y, config, number, rank, world))
    if rank == 0:
        import mlflow                                   # 記録は、一人だけがする
        mlflow.set_experiment("sold-next-7d")
        valid = {f"valid_{k}": v for k, v in m.score(net.module, *store.load("valid", config["data"])).items()}
        with mlflow.start_run(run_name=config["key"], tags={"key": config["key"], "features": f.VERSION, "code": store.CODE}):
            mlflow.log_params(config | {"workers": world})
            for i, h in enumerate(history):
                mlflow.log_metrics(h, step=i + 1)
            mlflow.log_metrics(valid)
            mlflow.pytorch.log_model(m.Scorer(net.module).eval(), name="model", input_example=x[:2].numpy())
        print(f"{world} つの Pod で {len(history)} 回、一巡り {history[-1]['seconds']:.1f} 秒。"
              f"valid の損失 {valid['valid_loss']:.4f}、AUC {valid['valid_auc']:.4f}", flush=True)
    dist.barrier()
    dist.destroy_process_group()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--key", required=True)              # この実行の名前。後の仕事が、この名前で探す
    p.add_argument("--data", default="training")
    for key, value in {"width": 64, "depth": 2, "batch": 8192, "epochs": 12, "seed": 0}.items():
        p.add_argument(f"--{key}", type=int, default=value)
    p.add_argument("--lr", type=float, default=0.001)
    run(vars(p.parse_args()))
