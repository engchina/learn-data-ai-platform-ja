"""「モデルの入力の変化」：毎日の新しい出品を、9 月の出品と比べた結果（第47章）。値は ranker の /drift から読む"""
BOARD = board("models", "モデルの入力の変化", [
    ("1. 学習したときと、同じ分布か", [("graph", "9 月とのずれ（PSI）。0.2 を超えたら調べる", 24, "none",
                             [(None, "green"), (0.2, "red")], [("psi", "特徴量")])]),
    ("2. 何が、どう変わったか", [("graph", "価格の比の中央値（新しい出品）", 12, "none", None, [("usual", "価格の比")]),
                        ("graph", "新しい出品の数", 12, "none", None, [("usual", "出品")])]),
], since="2026-08-31T15:00:00.000Z")
BOARD["time"]["to"] = "2026-11-30T14:59:59.000Z"
BOARD["refresh"] = ""

# 読み先を、Prometheus から ranker（Infinity）に替える
SOURCE = {"type": "yesoreyeram-infinity-datasource", "uid": "ranker"}
COLUMNS = {"9 月": [("day", "日", "timestamp"), ("feature", "特徴量", "string"), ("psi", "PSI", "number")],
           "価格": [("day", "日", "timestamp"), ("ratio", "価格の比", "number")],
           "新し": [("day", "日", "timestamp"), ("listings", "出品の数", "number")]}
for panel in BOARD["panels"]:
    for target in panel.get("targets", []):
        columns = COLUMNS[panel["title"][:3] if panel["title"].startswith("9") else panel["title"][:2]]
        panel["datasource"] = SOURCE
        panel["targets"] = [{"refId": "A", "datasource": SOURCE, "type": "json", "source": "url", "parser": "backend",
                             "url": "http://ranker.ml:8000/drift", "url_options": {"method": "GET"}, "root_selector": target["expr"],
                             "format": "timeseries", "columns": [{"selector": s, "text": t, "type": k} for s, t, k in columns]}]
        if target["expr"] == "psi":
            panel["fieldConfig"]["defaults"]["displayName"] = "${__field.labels.特徴量}"
            panel["fieldConfig"]["defaults"]["custom"]["thresholdsStyle"] = {"mode": "dashed"}
            panel["gridPos"]["h"] = 9
    if panel["gridPos"]["y"] > 1:
        panel["gridPos"]["y"] += 4
