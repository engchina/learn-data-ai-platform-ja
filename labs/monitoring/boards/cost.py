"""「費用」：第52章のサービス cost が計算した、一か月の費用。単価は、本書の仮の値"""
YEN = "locale"
SPARE = 'sum(cost_pod_requested{{resource="{0}"}})'
USED = 'sum(cost_pod_used{{resource="{0}"}})'
KNOWN = 'team!~"空き|共通|持ち主がない"'

BOARD = board("cost", "費用（一か月の円、仮の単価）", [
    ("1. いくらかかり、どこまで割り振れたか", [
        ("stat", "全体", 5, YEN, None, [("sum(cost_month_yen)", "")]),
        ("stat", "部署に割り振れた分", 5, YEN, [(None, "green")], [(f"sum(cost_month_yen{{{KNOWN}}})", "")]),
        ("stat", "共通の部品", 5, YEN, [(None, "yellow")], [('sum(cost_month_yen{team="共通"})', "")]),
        ("stat", "空き", 5, YEN, [(None, "orange")], [('sum(cost_month_yen{team="空き"})', "")]),
        ("stat", "持ち主がない", 4, YEN, [(None, "red")], [('sum(cost_month_yen{team="持ち主がない"})', "")]),
    ]),
    ("2. だれが、何に使っているか", [
        ("bar", "部署ごと（円）", 12, YEN, None, [(f"sort_desc(sum by (team) (cost_month_yen{{{KNOWN}}}))", "{{team}}")]),
        ("bar", "データセットごと、高い順に 8 本（円）", 12, YEN, None,
         [(f"topk(8, sum by (dataset) (cost_month_yen{{{KNOWN}}}))", "{{dataset}}")]),
    ]),
    ("3. 予約したうち、どれだけ使っているか", [
        ("graph", "CPU（コア）", 12, "none", None, [(SPARE.format("cpu"), "予約"), (USED.format("cpu"), "使った量")]),
        ("graph", "メモリー（GB）", 12, "none", None, [(SPARE.format("memory"), "予約"), (USED.format("memory"), "使った量")]),
    ]),
], since="now-1h")
BOARD["refresh"] = "1m"

# 横棒は、ほかの画面にない形なので、ここで作り替える
for panel in BOARD["panels"]:
    if panel["title"].endswith("（円）"):
        panel["type"] = "bargauge"
        panel["options"] = {"displayMode": "basic", "orientation": "horizontal", "valueMode": "color", "showUnfilled": False, "namePlacement": "left",
                            "reduceOptions": {"calcs": ["lastNotNull"], "values": False}}
        panel["fieldConfig"]["defaults"]["decimals"] = 0
        panel["gridPos"]["h"] += 3           # 8 本が、送らずに見えるように
    elif panel["title"].startswith(("3. ", "CPU", "メモリー")):
        panel["gridPos"]["y"] += 3
    if panel["type"] == "stat":
        panel["fieldConfig"]["defaults"]["decimals"] = 0
