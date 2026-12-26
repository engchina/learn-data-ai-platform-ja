"""「注文の道筋」：注文が流通総額に入るまでの時間と、一件ごとのトレースとログ（第49章）"""
VISIBLE = "shiosai_order_visible_seconds"
BOARD = board("order", "注文の道筋", [
    ("1. どれくらいで、流通総額に入るか", [
        ("graph", "注文から、流通総額に入るまで（点は、一件の注文）", 24, "s", None, [
            (f"histogram_quantile(0.5, sum by (le) (rate({VISIBLE}_bucket[1m])))", "半分の注文"),
            (f"histogram_quantile(0.99, sum by (le) (rate({VISIBLE}_bucket[1m])))", "99% の注文")])]),
    ("2. その一件は、どこで時間を使ったか（番号は、点から開くか、上の欄に入れる）", []),
], since="now-15m")

for target in BOARD["panels"][1]["targets"]:
    target["exemplar"] = True
TRACE, LOGS = {"type": "tempo", "uid": "tempo"}, {"type": "loki", "uid": "loki"}
BOARD["panels"] += [
    {"id": 10, "type": "traces", "title": "トレース", "datasource": TRACE, "gridPos": {"x": 0, "y": 7, "w": 24, "h": 14},
     "targets": [{"refId": "A", "datasource": TRACE, "queryType": "traceql", "query": "$trace"}]},
    {"id": 11, "type": "logs", "title": "同じ番号のログ", "datasource": LOGS, "gridPos": {"x": 0, "y": 21, "w": 24, "h": 6},
     "targets": [{"refId": "A", "datasource": LOGS, "expr": '{service_name=~".+"} | trace_id="$trace"'}],
     "options": {"showTime": True, "wrapLogMessage": True, "sortOrder": "Ascending", "dedupStrategy": "none",
                 "enableLogDetails": True, "showLabels": False}}]
BOARD["templating"]["list"] = [{"name": "trace", "label": "トレースの番号", "type": "textbox", "query": "", "current": {"value": "", "text": ""}}]
