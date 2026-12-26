"""影響する範囲の求め方（labs/lineage/impact.py）のテスト。Marquez の答えの形を、手で作って渡す"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from impact import impact  # noqa: E402


def facet(fields, everywhere=()):
    at = lambda text: dict(zip(("name", "field"), text.split(":")))
    return {"fields": {c: {"inputFields": [at(i) for i in f]} for c, f in fields.items()}, "dataset": [at(i) for i in everywhere]}


TABLES = {
    "market.orders": (["day", "status", "fee", "total"], {}),
    "mart.daily": (["day", "amount", "rows"], facet({"day": ["market/orders:day"], "amount": ["market/orders:total"]}, ["market/orders:status"])),
    "mart.count": (["day", "rows"], facet({"day": ["mart/daily:day"], "rows": ["mart/daily:rows"]})),
    "mart.report": (["amount"], facet({"amount": ["mart/daily:amount"]})),
}


def test_only_tables_that_use_the_column():
    assert impact(TABLES, "market.orders", ["fee"]) == []
    assert impact(TABLES, "market.orders", ["total"]) == [(1, "mart.daily", ["amount"]), (2, "mart.report", ["amount"])]


def test_filter_column_spreads_to_every_column():
    found = {t: c for _, t, c in impact(TABLES, "market.orders", ["status"])}
    assert found == {"mart.daily": ["day", "amount", "rows"], "mart.count": ["rows", "day"][::-1], "mart.report": ["amount"]}


def test_wrong_rows_spread_to_every_table():
    assert [t for _, t, _ in impact(TABLES, "market.orders")] == ["mart.daily", "mart.count", "mart.report"]


def test_table_read_by_two_paths():
    both = {**TABLES, "mart.both": (["a", "b"], facet({"a": ["market/orders:total"], "b": ["mart/report:amount"]}))}
    assert impact(both, "market.orders", ["total"])[-1] == (3, "mart.both", ["a", "b"])
