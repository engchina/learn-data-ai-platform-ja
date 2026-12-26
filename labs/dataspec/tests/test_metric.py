"""第39章：指標の仕様の単体テスト"""
import duckdb
import pytest
from dataspec import metric, model


@pytest.fixture
def real():
    specs, _ = model.load()
    return metric.load()[0], specs, model.shapes(specs)[0]


def wrong(real, **changes):
    metrics, specs, tables = real
    return metric.check({**metrics, "new": metrics["gmv"].model_copy(update={"name": "new", **changes})}, specs, tables).get("new", [])


def test_metrics_are_good(real):
    assert metric.check(*real) == {}


def test_same_name_and_same_calculation_are_refused(real):
    assert len(wrong(real)) == 2
    assert wrong(real, label="別の名前", where=["NOT status = 'cancelled'"]) == ["gmv（流通総額）と、同じ計算です"]


def test_metric_without_a_dataset_is_refused(real):
    assert wrong(real, label="別の名前", where=["status = 'paid'"]) == ["この計算を持つデータセットがありません"]


def test_table_and_source_give_the_same_value(real):
    """元の表から計算しても、データセットから計算しても、同じ値になる"""
    metrics, specs, tables = real
    db, days = duckdb.connect(), {"first": "2026-11-01", "last": "2026-11-02"}
    db.execute("""CREATE TABLE listings AS SELECT * FROM (VALUES (1, '本'), (2, '家電')) t(listing_id, category);
        CREATE TABLE orders AS SELECT * FROM (VALUES (1, DATE '2026-11-01', 1, 100, 160, 'paid'), (2, DATE '2026-11-01', 2, 200, 270, 'cancelled'),
          (3, DATE '2026-11-02', 2, 300, 380, 'paid')) t(order_id, day, listing_id, item_amount, total_amount, status);
        CREATE TABLE daily_gmv AS SELECT day, category, count(*) AS orders, sum(total_amount) AS gmv
          FROM orders JOIN listings USING (listing_id) WHERE status <> 'cancelled' GROUP BY ALL""")
    m = metrics["gmv"]
    for by in ([], ["day"], ["day", "category"], ["month"]):
        base, sql = metric.sql_from(m, by, specs, tables)
        assert base == "daily_gmv"
        a, b = (db.execute(metric.duckdb(q), days).fetchall() for q in (sql, metric.sql_source(m, by, tables)))
        assert sorted(a) == sorted(b) != []
