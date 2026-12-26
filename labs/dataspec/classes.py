"""列の分類を読み、仕様から作るデータセットの列にも、元の列の分類を引き継ぐ"""
from collections import Counter

import yaml

from .graph import meaning
from .model import HERE, ordered, sources


def load(tables=None, text=None):
    """({(元の表, 列): 分類}, 誤りの列)"""
    tables = tables or sources()
    listed = [((t, c), k) for k, ts in yaml.safe_load(text or (HERE / "classes.yaml").read_text()).items() for t, cs in ts.items() for c in cs]
    every, times = {(t, c) for t, table in tables.items() for c in table.columns}, Counter(key for key, _ in listed)
    wrong = [f"{t}.{c} の分類がありません" for t, c in sorted(every - times.keys())]
    wrong += [f"{t}.{c} という列はありません" for t, c in sorted(times.keys() - every)]
    wrong += [f"{t}.{c} の分類が {n} つあります" for (t, c), n in sorted(times.items()) if n > 1]
    return dict(listed), wrong


def spread(specs, tables, found):
    """{表の名前: {列: (分類, 元の列)}}。軸は、元の列の分類を引き継ぐ。合計と件数は、一般とみなす"""
    out = {tables[t].table: {c: (found[t, c], None) for c in tables[t].columns} for t in sources()}
    for name in ordered(specs):
        columns = meaning(name, specs, tables)[1]
        out[tables[name].table] = {c: (found[tuple(of.split("."))], of) if how in ("key", "month") else ("一般", of) for c, (how, of) in columns.items()}
    return out
