"""売れやすさのモデルと、学習の一巡り。Ray（第43章）でも Kubeflow（第44章）でも、同じものを使う"""
import time

import numpy as np
import torch
from sklearn.metrics import log_loss, roc_auc_score
from torch import nn


class Net(nn.Module):
    """入力をそろえてから、同じ幅の層を重ねる。答えは、確率にする前の値"""

    def __init__(self, width, depth, mean, std):
        super().__init__()
        self.register_buffer("mean", torch.as_tensor(mean, dtype=torch.float32))
        self.register_buffer("std", torch.as_tensor(std, dtype=torch.float32))
        sizes = [len(mean)] + [width] * depth
        layers = [m for a, b in zip(sizes, sizes[1:]) for m in (nn.Linear(a, b), nn.ReLU())]
        self.layers = nn.Sequential(*layers, nn.Linear(sizes[-1], 1))

    def forward(self, x):
        return self.layers((x - self.mean) / self.std).squeeze(-1)


class Scorer(nn.Module):
    """配信に使う形。売れる確率を返す"""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x):
        return torch.sigmoid(self.net(x))


def build(config, x):
    torch.manual_seed(config["seed"])                    # どのワーカーも、同じ重みから始める
    return Net(config["width"], config["depth"], x.mean(0), x.std(0) + 1e-6)


def epoch(model, optimizer, x, y, config, number, rank=0, world=1):
    """データを一巡りする。並べ替えは、回の番号だけで決まる"""
    random = np.random.default_rng((config["seed"], number))
    order = random.permutation(len(x))
    mine, size = order[rank::world], config["batch"] // world
    steps, total = len(x) // world // size, 0.0
    loss_of, started = nn.BCEWithLogitsLoss(), time.perf_counter()
    model.train()
    for i in range(steps):
        rows = torch.from_numpy(mine[i * size:(i + 1) * size])
        loss = loss_of(model(x[rows]), y[rows])
        optimizer.zero_grad()
        loss.backward()         # ワーカーの間で、勾配を平均する
        optimizer.step()
        total += loss.item()
    return {"train_loss": total / steps,
            "seconds": time.perf_counter() - started}


def points(p, y):
    """確率と答えから、AUC と損失を計算する"""
    p = p.numpy().astype("float64")
    return {"auc": float(roc_auc_score(y, p)), "loss": float(log_loss(y, p))}


def score(model, x, y):
    model.eval()
    with torch.no_grad():
        return points(torch.sigmoid(model(x)), y)
