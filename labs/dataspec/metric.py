"""指標の仕様 MetricSpec の形と検査。計算は、データセットの仕様に直して、同じ道具に任せる"""
from pathlib import Path

import sqlglot
from sqlglot import exp

from . import graph, model
from .model import HERE, Column, DatasetSpec, Strict, owner_of
from .sql import select


class MetricSpec(Strict):
    name: str
    label: str                          # 画面に出す名前。二つの指標に、同じ名前は付けられない
    owner: str                          # 定義を変えてよい人
    unit: str
    description: str
    source: str
    join: dict[str, str] = {}
    where: list[str] = []
    value: Column                       # sum か count
    axes: list[str]                     # この軸でなら、分けて見られる

    @property
    def inputs(self):
        return [self.source, *self.join]


def dataset(m, by, tables):
    """指標を、by の軸で集計するデータセットの仕様に直す。軸に使わない表は、結合しない"""
    time = tables[m.source].time
    columns = {a: Column(month=time) if a == "month" else Column(key=a) for a in by}
    needed = {owner_of(m, c.how[1], tables) for c in columns.values()}
    return DatasetSpec(name=m.name, owner=m.owner, description=m.description, source=m.source, where=m.where,
                       join={t: c for t, c in m.join.items() if t in needed},
                       partition=next((a for a in ("day", "month") if a in by), None), columns={**columns, "value": m.value})


def provider(m, specs, tables):
    """指標と同じ計算を持ち、いちばん軸の少ないデータセット。なければ None"""
    mine, _ = graph.meaning(m.name, {m.name: dataset(m, m.axes, tables)}, tables)
    found = {n: graph.meaning(n, specs, tables)[0] for n in sorted(specs)}
    return min((n for n, has in found.items() if graph.inside(mine, has)), key=lambda n: (len(found[n].keys), n), default=None)


def load(folder=HERE / "metrics", extra=(), kind=MetricSpec):
    """指標をすべて読む。({名前: 指標}, {名前: 誤りの列})"""
    return model.load(folder, extra, kind)


def check(metrics, specs, tables):
    """指標どうしの食い違いと、値の出どころを調べる。{名前: 誤りの列}"""
    wrong, labels, meanings = {}, {}, {}
    for name, m in metrics.items():
        want = dataset(m, m.axes, tables)
        problems = model.shape(want, tables)[1]
        if not problems:
            mine, _ = graph.meaning(name, {name: want}, tables)
            other = labels.setdefault(m.label, name)
            if other != name:
                problems.append(f"「{m.label}」は、もう {other} が使っています")
            other = meanings.setdefault((mine.source, mine.where, mine.values), name)
            if other != name:
                problems.append(f"{other}（{metrics[other].label}）と、同じ計算です")
            if not provider(m, specs, tables):
                problems.append("この計算を持つデータセットがありません")
        if problems:
            wrong[name] = problems
    return wrong


def sql_from(m, by, specs, tables):
    """指標を、それを持つデータセットから計算する SQL。(データセットの名前, SQL)"""
    base = provider(m, specs, tables)
    made = graph.rewrite("この指標", base, {**specs, "この指標": dataset(m, by, tables)}, tables)
    return base, select(made, tables, period=True)


def sql_source(m, by, tables):
    """指標を、元の表から計算する SQL"""
    return select(dataset(m, by, tables), tables, period=True)


def duckdb(text):
    """Spark の SQL を、DuckDB の SQL に直す。表は、カタログの名前を外して呼ぶ"""
    tree = sqlglot.parse_one(text, dialect="spark")
    for t in tree.find_all(exp.Table):
        t.set("catalog", None)
        t.set("db", None)
    return tree.sql("duckdb")
