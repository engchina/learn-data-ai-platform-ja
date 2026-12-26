"""第38章：重なりを見つけ、まとめる計画の単体テスト"""
import pytest

from dataspec import build, graph, model
from dataspec.model import Column, DatasetSpec


def spec(name, columns, **more):
    return DatasetSpec(**{"name": name, "owner": "x", "description": "x", "source": "orders", "partition": None,
                          "columns": {n: Column(**{how: of}) for n, (how, of) in columns.items()}} | more)


DAILY = {"day": ("key", "day"), "seller": ("key", "seller_id"), "sales": ("sum", "item_amount")}


def found(*specs):
    specs = {s.name: s for s in specs}
    tables, wrong = model.shapes(specs)
    assert wrong == {}
    return graph.overlaps(specs, tables)


def test_names_and_style_do_not_matter():
    a = spec("a", DAILY, where=["status <> 'cancelled'", "tax > 0"])
    b = spec("b", {"shop": ("key", "seller_id"), "total": ("sum", "item_amount"), "d": ("key", "day")}, where=["0 < tax", "NOT status = 'cancelled'"])
    assert found(a, b)[0] == [["a", "b"]]


def test_different_condition_is_not_the_same():
    assert found(spec("a", DAILY), spec("b", DAILY, where=["status = 'paid'"])) == ([], {}, [])


def test_month_comes_from_day_but_not_the_other_way():
    monthly = {"month": ("month", "day"), "sales": ("sum", "item_amount")}
    assert found(spec("a", DAILY), spec("b", monthly))[1] == {"b": "a"}


def test_join_that_may_drop_rows_is_not_contained():
    by_category = {"day": ("key", "day"), "category": ("key", "category"), "sales": ("sum", "item_amount")}
    total = {"day": ("key", "day"), "sales": ("sum", "item_amount")}
    assert found(spec("a", by_category, join={"listings": "listing_id"}), spec("b", total))[1] == {}


def test_sum_of_sum_goes_back_to_the_first_table():
    again = spec("b", {"month": ("month", "day"), "sales": ("sum", "sales")}, source="a")
    direct = spec("c", {"month": ("month", "day"), "sales": ("sum", "item_amount")})
    assert found(spec("a", DAILY), again, direct)[0] == [["b", "c"]]


def test_rows_of_a_made_table_are_not_orders():
    orders = spec("b", {"day": ("key", "day"), "n": ("count", "*")}, source="a")
    specs = {"a": spec("a", DAILY), "b": orders}
    assert graph.meaning("b", specs, model.shapes(specs)[0])[0].source == "a"


@pytest.fixture
def real():
    specs, _ = model.load()
    return specs, model.shapes(specs)[0]


def test_plan_keeps_every_meaning_and_column(real):
    specs, tables = real
    _, new = graph.share(specs, tables, model.shapes)
    after, wrong = model.shapes(new)
    assert wrong == {}
    for name in specs:
        assert graph.meaning(name, specs, tables)[0] == graph.meaning(name, new, after)[0]
        assert tables[name] == after[name]


def test_shared_plan_has_nothing_left_to_share(real):
    specs, tables = real
    _, new = graph.share(specs, tables, model.shapes)
    _, within, alike = graph.overlaps(new, model.shapes(new)[0])
    assert (within, alike) == ({}, [])


def test_bundle_makes_everything_once_after_its_source(real):
    specs, tables = real
    _, new = graph.share(specs, tables, model.shapes)
    groups = build.bundles(new)
    made = [n for names in groups.values() for n in names]
    assert sorted(made) == sorted(new)
    assert all(made.index(i) < made.index(n) for n in made for i in new[n].inputs if i in new)
    assert set(groups) == {"daily_sales", "seller_daily_sales", "shared_day_category"}


def test_dataset_with_two_sources_gets_its_own_job():
    specs = {"a": spec("a", DAILY), "b": spec("b", DAILY),
             "c": spec("c", {"day": ("key", "day")}, source="a", join={"b": "day"})}
    assert build.bundles(specs) == {"a": ["a"], "b": ["b"], "c": ["c"]}
