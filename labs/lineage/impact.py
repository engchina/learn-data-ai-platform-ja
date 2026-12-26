"""誤りの影響する範囲を、Marquez に集まった関係から求める

    python3 labs/lineage/impact.py market.orders                    行が誤っているとき
    python3 labs/lineage/impact.py market.orders shipping_fee …     列の値が誤っているとき
    --names を付けると、やり直すデータセットの名前だけを、順に , でつないで出す
"""
import json
import sys
import urllib.parse
from pathlib import Path

LABS = Path(__file__).parents[1]
sys.path[:0] = [str(LABS / "lakehouse"), str(LABS / "monitoring")]

STORE = "s3://shiosai-lake"       # データセットの名前空間。OpenLineage の部品が、表の置き場所から付ける


def fetch():
    """{表: (列の名前, 列の関係)}。関係は、いちばん新しい実行のもの。元の表の関係は空"""
    import kube
    with kube.forward("marquez", 5000, "lineage") as url:
        def get(path):
            return json.loads(kube.http("GET", f"{url}/api/v1/namespaces/{urllib.parse.quote(STORE, safe='')}/datasets{path}")[1])

        # 一覧の答えには、関係が一部のデータセットの分しか入らない。一つずつ取る
        found = [get("/" + urllib.parse.quote(d["name"], safe="")) for d in get("?limit=500")["datasets"]]
    return {d["name"].replace("/", "."): ([f["name"] for f in d["fields"]], d["facets"].get("columnLineage") or {}) for d in found}


def inputs(facet):
    """関係に出てくる、元の列のすべて"""
    return [*facet.get("dataset", []), *(i for f in facet.get("fields", {}).values() for i in f["inputFields"])]


def wrong_columns(names, facet, wrong):
    """wrong（{表: 誤った列}）から、誤りが伝わる列"""
    bad = lambda i: i["field"] in wrong.get(i["name"].replace("/", "."), ())
    # 絞り込み、結合、集計の軸に使う列が誤っていれば、すべての列が誤る
    if any(bad(i) for i in facet.get("dataset", [])):
        return set(names)
    return {c for c, f in facet.get("fields", {}).items() if any(bad(i) for i in f["inputFields"])}


def impact(tables, start, columns=()):
    """[(段, 表, 影響する列)]。元に近いものから並べる"""
    wrong = {start: set(columns or tables[start][0])}
    while True:                   # 広がらなくなるまで、たどる
        new = {t: set(names) if not columns and any(i["name"].replace("/", ".") in wrong for i in inputs(f))
               else wrong_columns(names, f, wrong) for t, (names, f) in tables.items() if t != start}
        new = {start: wrong[start]} | {t: c for t, c in new.items() if c}
        if new == wrong:
            break
        wrong = new

    def level(t):
        before = {i["name"].replace("/", ".") for i in inputs(tables[t][1])} & wrong.keys()
        return 0 if t == start else 1 + max(map(level, before))
    return sorted((level(t), t, [n for n in tables[t][0] if n in wrong[t]]) for t in wrong if t != start)


if __name__ == "__main__":
    from ask import table
    start, *columns = [a for a in sys.argv[1:] if a != "--names"]
    tables = fetch()
    if unknown := set(columns) - set(tables.get(start, ([],))[0]):
        sys.exit(f"{start} に、{'、'.join(unknown)} という列はありません")
    found = impact(tables, start, columns)
    if "--names" in sys.argv:
        print(",".join(t.split(".")[1] for _, t, _ in found))
    else:
        table([["段", "データセット", "影響する列"], *([str(n), t, "、".join(c)] for n, t, c in found)])
        print(f"影響する {len(found)}、影響しない {sum(bool(f) for _, f in tables.values()) - len(found)}")
