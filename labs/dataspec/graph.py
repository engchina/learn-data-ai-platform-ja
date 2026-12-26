"""仕様どうしの関係を調べ、重なる計算を一つにまとめる計画を作る"""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

from sqlglot import exp

from .model import Column, DatasetSpec, ordered, owner_of, predicate


@dataclass(frozen=True)
class Meaning:
    """計算の中身。元の表までさかのぼり、列に付けた名前を取り去った形。同じなら、結果も同じ"""
    source: str
    joins: frozenset                    # {(つなぐ表, つなぐ列)}
    where: frozenset                    # {条件}
    keys: frozenset                     # {(key か month, 元の列)}
    values: frozenset                   # {(sum か count, 元の列)}


def meaning(name, specs, tables, through=True):
    """(計算の中身, {列の名前: (作り方, 元の列)})。元がデータセットなら、その元の表までさかのぼる"""
    spec = specs[name]
    base, above = None, {}
    if through and spec.source in specs:
        base, above = meaning(spec.source, specs, tables)

    def root(column):
        """列を、元の表の列に直す"""
        table = owner_of(spec, column, tables)
        return above[column] if base and table == spec.source else ("key", f"{table}.{column}")

    columns = {}
    for out, column in spec.columns.items():
        how, of = column.how
        if how == "count":
            found = None if base else ("count", "*")        # 集計した後の行の数は、元の行の数ではない
        else:
            kind, origin = root(of)
            if how in ("key", "month"):
                found = ("month" if "month" in (kind, how) else "key", origin) if kind in ("key", "month") else None
            elif base:
                found = (kind, origin) if kind in ("sum", "count") else None     # 合計の合計は、合計
            else:
                found = ("sum", origin)
        if found is None:
            return meaning(name, specs, tables, through=False)
        columns[out] = found
    where = set(base.where) if base else set()
    for text in spec.where:
        condition = predicate(text)
        for c in condition.find_all(exp.Column):
            kind, origin = root(c.name)
            if kind != "key":
                return meaning(name, specs, tables, through=False)
            c.replace(exp.column(origin.split(".")[1], origin.split(".")[0]))
        where.add(condition.sql("spark"))
    joins = {(t, root(c)[1]) for t, c in spec.join.items()} | set(base.joins if base else ())
    keys = {v for v in columns.values() if v[0] in ("key", "month")}
    return Meaning(base.source if base else spec.source, frozenset(joins), frozenset(where),
                   frozenset(keys), frozenset(columns.values()) - keys), columns


def inside(a, b):
    """a が、b を足し合わせるだけで作れるか。条件が違うものは、作れないとみなす"""
    extra = a.joins - b.joins
    return (a.source == b.source and a.joins >= b.joins and a.where == b.where and a.values <= b.values
            and all(("key", c) in b.keys for _, c in extra)
            and all(k in b.keys or ("key", k[1]) in b.keys or k[1].split(".")[0] in {t for t, _ in extra} for k in a.keys))


def ancestors(name, specs):
    """元になっているデータセットの、すべて"""
    return {a for i in specs[name].inputs if i in specs for a in {i, *ancestors(i, specs)}}


def path(name, specs):
    """元の表から name までの、いちばん長い道"""
    return max((path(i, specs) for i in specs[name].inputs if i in specs), key=len, default=[]) + [name]


def overlaps(specs, tables):
    """重なりを見つける。([同じ計算の組], {含まれるもの: 含むもの}, [軸が同じ組])"""
    all_ = {n: meaning(n, specs, tables)[0] for n in sorted(specs)}
    groups = defaultdict(list)
    for name, m in all_.items():
        groups[m].append(name)
    used = {i for s in specs.values() for i in s.inputs}
    # 残す一本は、ほかが使っているもの。なければ、名前の順
    same = [sorted(g, key=lambda n: (n not in used, n)) for g in groups.values() if len(g) > 1]
    left = [n for n in all_ if not any(n in g[1:] for g in same)]
    within = {}
    for a in left:
        around = [b for b in left if b != a and inside(all_[a], all_[b])]
        if around and not ancestors(a, specs):              # もう、ほかから作っているものは除く
            within[a] = min(around, key=lambda b: (len(all_[b].keys), b))
    groups = defaultdict(list)
    for n in left:
        if n not in within and not ancestors(n, specs):
            m = all_[n]
            groups[m.source, m.joins, m.where, m.keys].append(n)
    return same, within, [g for g in groups.values() if len(g) > 1]


def rewrite(name, onto, specs, tables):
    """name を、onto を足し合わせて作る形に書き直す。列の名前は変えない"""
    m, columns = meaning(name, specs, tables)
    base, made = meaning(onto, specs, tables)
    out = {v: k for k, v in made.items()}

    def column(how, of):
        if (how, of) in out:
            return Column(key=out[how, of]) if how in ("key", "month") else Column(sum=out[how, of])
        return Column(month=out["key", of]) if how == "month" else Column(key=of.split(".")[1])

    return specs[name].model_copy(update={
        "source": onto, "where": [], "join": {t: out["key", c] for t, c in m.joins - base.joins},
        "columns": {n: column(*v) for n, v in columns.items()}})


def share(specs, tables, shapes):
    """まとめた後の仕様を返す。([(すること, 名前, 元)], 新しい仕様)"""
    same, within, alike = overlaps(specs, tables)
    new, steps = dict(specs), []
    for group in alike:
        first = specs[group[0]]
        _, columns = meaning(group[0], specs, tables)
        keys = {k: Column(**{how: of.split(".")[1]}) for k, (how, of) in columns.items() if how in ("key", "month")}
        values = {v for n in group for v in meaning(n, specs, tables)[1].values() if v[0] in ("sum", "count")}
        shared = DatasetSpec(
            name="shared_" + "_".join(keys), owner="基盤", description="、".join(group) + " の元になる中間データ", source=first.source,
            join=first.join, where=first.where, partition=first.partition,
            columns=keys | {"row_count" if how == "count" else of.split(".")[1]: Column(**{how: of.split(".")[-1]}) for how, of in sorted(values)})
        new[shared.name] = shared
        steps.append(("中間データを足す", shared.name, "、".join(first.inputs)))
        within = within | {n: shared.name for n in group}
    tables, _ = shapes(new)
    onto = {n: g[0] for g in same for n in g[1:]} | within
    for name, base in sorted(onto.items()):
        steps.append(("元を替える", name, base))
    done = {n: rewrite(n, b, new, tables) for n, b in onto.items()}
    return steps, {**new, **done}


def scans(specs, tables):
    """元の表を読む回数。{表: 回数}"""
    count = defaultdict(int)
    for s in specs.values():
        for i in s.inputs:
            if i not in specs:
                count[i] += 1
    return dict(sorted(count.items()))
