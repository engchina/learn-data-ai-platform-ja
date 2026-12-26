"""第41章：列の分類の検査と、データセットへの引き継ぎのテスト"""
from dataspec import classes, model

TABLES = {"users": model.Table("internal.users", {"name": "string", "prefecture": "string"})}


def test_every_column_has_one_class():
    assert classes.load()[1] == []


def test_missing_extra_and_double_are_refused():
    _, wrong = classes.load(TABLES, "個人: {users: [name, mail]}\n一般: {users: [name]}")
    assert wrong == ["users.prefecture の分類がありません", "users.mail という列はありません", "users.name の分類が 2 つあります"]


def test_class_follows_the_column_into_datasets():
    specs, _ = model.load()
    tables, _ = model.shapes(specs)
    made = classes.spread(specs, tables, classes.load()[0])
    assert made["mart.top_sellers"]["name"] == ("個人", "sellers.name")
    assert made["mart.top_sellers"]["item_sales"][0] == "一般"
