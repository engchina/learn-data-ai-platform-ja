"""第40章：仕様に書いた検査のテスト"""
from dataspec import build, model


def test_check_with_unknown_column_is_refused():
    spec = model.load()[0]["daily_gmv"].model_copy(update={"checks": {"負でない": "item_amount >= 0"}})
    assert "検査「負でない」の item_amount" in "".join(model.shape(spec, model.sources())[1])


def test_audit_checks_every_axis():
    specs, _ = model.load()
    made = build.plan(specs, model.shapes(specs)[0], audit=True)
    assert "seller_id IS NOT NULL" in made["seller_daily_sales"]["checks"].values()
    assert "checks" not in build.plan(specs, model.shapes(specs)[0])["seller_daily_sales"]
