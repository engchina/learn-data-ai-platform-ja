"""「流通総額」：指標の API から読む。計算の仕方は、画面には書かない（第39章）"""
API = "http://metrics-api.lakehouse:8000/metrics"
PERIOD = "first=${__from:date:YYYY-MM-DD}&last=${__to:date:YYYY-MM-DD}"


def values(name, by=""):
    return f"{API}/{name}/values?{PERIOD}&by={by}"


BOARD = board("metrics", "流通総額", [
    ("1. いくらか", [("stat", label + "（円）", 8, "locale", None, [(values(name), label)])
                  for label, name in (("流通総額", "gmv"), ("注文の金額", "ordered_amount"), ("商品の売上", "item_sales"))]),
    ("2. いつ、何が売れたか", [("graph", "日ごとの流通総額（円）", 12, "locale", None, [(values("gmv", "day"), "流通総額")]),
                        ("graph", "分類ごと、日ごとの流通総額（円）", 12, "locale", None, [(values("gmv", "day,category"), "分類")])]),
    ("3. 何を数えた数字か", [("stat", "指標の定義", 24, "none", None, [(API, "")])]),
], since="2026-08-31T15:00:00.000Z")
BOARD["time"]["to"] = "2026-11-30T14:59:59.000Z"
BOARD["refresh"] = ""

# 読み先を、Prometheus から指標の API（Infinity）に替える
SOURCE = {"type": "yesoreyeram-infinity-datasource", "uid": "metrics-api"}
KIND = {"day": "timestamp", "value": "number"}
TITLE = {"day": "日", "category": "分類", "value": "金額", "label": "指標", "description": "数え方", "owner": "担当", "table": "元の表"}
for panel in BOARD["panels"]:
    for target in panel.get("targets", []):
        url = target["expr"]
        names = ["label", "description", "owner", "table"] if url == API else [*filter(None, url.split("by=")[1].split(",")), "value"]
        panel["datasource"] = SOURCE
        panel["targets"] = [{"refId": "A", "datasource": SOURCE, "type": "json", "source": "url", "parser": "backend", "url": url,
                             "url_options": {"method": "GET"}, "root_selector": "" if url == API else "rows",
                             "format": "timeseries" if "day" in names else "table",
                             "columns": [{"selector": n, "text": TITLE[n], "type": KIND.get(n, "string")} for n in names]}]
        if url == API:
            panel["type"], panel["options"] = "table", {"cellHeight": "sm"}
            panel["gridPos"]["h"] = 6
            panel["fieldConfig"]["overrides"] = [{"matcher": {"id": "byName", "options": TITLE["description"]},
                                                  "properties": [{"id": "custom.width", "value": 760}]}]
            panel["transformations"] = [{"id": "organize", "options": {"indexByName": {TITLE[n]: i for i, n in enumerate(names)}}}]
        if "category" in names:
            panel["fieldConfig"]["defaults"]["displayName"] = "${__field.labels.分類}"
