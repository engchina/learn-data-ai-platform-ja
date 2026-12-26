"""第37章：仕様の検査と、生成するものの単体テスト"""
import pytest
import yaml

from dataspec import build, model, sql

SPEC = """
name: sample
owner: 分析
description: 試し
source: orders
where: ["status <> 'cancelled'"]
partition: day
columns:
  day:   {key: day}
  sales: {sum: item_amount}
"""


@pytest.fixture
def tried(tmp_path):
    """仕様の一部を書き換えて検査し、誤りの列を返す"""
    def run(**changes):
        path = tmp_path / "sample.yaml"
        path.write_text(yaml.safe_dump(yaml.safe_load(SPEC) | changes, allow_unicode=True))
        spec, wrong = model.read(path)
        return wrong or model.shape(spec, model.sources())[1]
    return run


def test_all_specs_are_right():
    specs, wrong = model.load()
    assert wrong == {} and model.shapes(specs)[1] == {}


def test_right_spec_has_no_problem(tried):
    assert tried() == []


@pytest.mark.parametrize("changes, message", [
    ({"wehre": []}, "知らない項目"),
    ({"source": "refunds"}, "ありません"),
    ({"join": {"listings": "seller_id"}}, "行が増えます"),
    ({"where": ["state = 'paid'"]}, "state"),
    ({"where": ["status = = 'paid'"]}, "条件を読めません"),
    ({"partition": "month"}, "日付の列"),
    ({"columns": {"day": {"key": "day"}, "x": {"sum": "status"}}}, "合計できません"),
    ({"columns": {"day": {"key": "day"}, "x": {"key": "tax", "sum": "tax"}}}, "どれか一つ"),
])
def test_wrong_spec_is_refused(tried, changes, message):
    assert message in "".join(tried(**changes))


def test_cycle_is_refused():
    a = model.DatasetSpec(**yaml.safe_load(SPEC))
    wrong = model.shapes({"a": a.model_copy(update={"name": "a", "source": "b"}), "b": a.model_copy(update={"name": "b", "source": "a"})})[1]
    assert "循環" in str(wrong)


def test_sql_names_the_table_of_every_column():
    specs, _ = model.load()
    made = sql.select(specs["daily_gmv"], model.shapes(specs)[0])
    assert "sum(orders.total_amount) AS gmv" in made and "listings.category AS category" in made
    assert "orders.day BETWEEN :first AND :last" in made


def test_dag_runs_after_its_inputs():
    made = build.dag(model.load()[0])
    compile(made, "datasets.py", "exec")
    assert "daily_gmv >> finance_report" in made
