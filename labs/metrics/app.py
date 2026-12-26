"""指標を配る API。定義は labs/dataspec/metrics/、値は Iceberg の mart から

    GET /metrics                 指標の一覧と定義
    GET /metrics/{名前}/values   値。by（軸）、first と last（日）を選べる
"""
import os
from datetime import date

import duckdb
from dataspec import metric, model
from fastapi import FastAPI, HTTPException
from pyiceberg.catalog import load_catalog
from pyiceberg.expressions import And, GreaterThanOrEqual, LessThanOrEqual

SPECS, _ = model.load()
TABLES, _ = model.shapes(SPECS)
METRICS, _ = metric.load()
app = FastAPI(title="しおさいマーケットの指標")
catalog = load_catalog("shiosai", type="rest", uri="http://polaris:8181/api/catalog", warehouse="shiosai", scope="PRINCIPAL_ROLE:ALL",
                       credential=os.environ["POLARIS_CREDENTIAL"], **{"oauth2-server-uri": "http://polaris:8181/api/catalog/v1/oauth/tokens"})


def definition(m):
    base = metric.provider(m, SPECS, TABLES)
    return {**m.model_dump(include={"name", "label", "owner", "unit", "description", "axes"}),
            "formula": metric.sql_source(m, [], TABLES), "table": TABLES[base].table}


def find(name):
    if name not in METRICS:
        raise HTTPException(404, f"{name} という指標はありません。あるもの：{'、'.join(METRICS)}")
    return METRICS[name]


@app.get("/healthz")
def healthz():
    return {"metrics": len(METRICS)}


@app.get("/metrics")
def metrics():
    return [definition(m) for m in METRICS.values()]


def axes_of(m, by):
    """分ける軸。定義にない軸なら断る。月は、日から作れる"""
    axes, allowed = [a for a in by.split(",") if a], m.axes + ["month"] * ("day" in m.axes)
    if wrong := [a for a in axes if a not in allowed]:
        raise HTTPException(400, f"{m.label}は、{'・'.join(wrong)} では分けられません。分けられるのは {'・'.join(allowed)}")
    return axes


def read(table, day, first, last):
    """Iceberg の表から、期間の行だけを読む"""
    return table.scan(And(GreaterThanOrEqual(day, first.isoformat()), LessThanOrEqual(day, last.isoformat()))).to_arrow()


@app.get("/metrics/{name}/values")
def values(name: str, first: date, last: date, by: str = ""):
    m = find(name)
    axes = axes_of(m, by)
    base, sql = metric.sql_from(m, axes, SPECS, TABLES)   # 定義から作る
    table = catalog.load_table(TABLES[base].table)
    db = duckdb.connect()
    db.register(base, read(table, TABLES[base].time, first, last))
    got = db.execute(metric.duckdb(sql), {"first": first, "last": last})
    names = [column[0] for column in got.description]
    rows = [dict(zip(names, row)) for row in sorted(got.fetchall(), key=str)]
    for row in rows:
        row["value"] = int(row["value"] or 0)
    return {"metric": m.name, "label": m.label, "unit": m.unit,
            "snapshot": str(table.current_snapshot().snapshot_id),
            "rows": rows}
