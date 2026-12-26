"""第17章：ダッシュボードの JSON を作る。行（問い）と、その中のパネルを並べるだけにする

    python3 labs/monitoring/board.py     labs/monitoring/boards/*.py から dashboards/*.json を作る

パネルの書き方：(形, 題, 幅, 単位, しきい値, [(PromQL, 凡例), …])
  形は stat（いまの値）か graph（変化）。幅は全体を 24 とする。
  しきい値は [(値, 色), …]。はじめの値は None（いちばん下）。
"""
import json
import runpy
from pathlib import Path

HERE = Path(__file__).parent
SOURCE = {"type": "prometheus", "uid": "prometheus"}


def panel(number, x, y, height, kind, title, width, unit, steps, queries):
    line = kind == "graph"
    steps = steps or [(None, "blue")]
    return {
        "id": number, "title": title, "type": "timeseries" if line else "stat", "datasource": SOURCE,
        "gridPos": {"x": x, "y": y, "w": width, "h": height},
        "targets": [{"refId": chr(65 + i), "expr": q, "legendFormat": name, "datasource": SOURCE, "range": line, "instant": not line}
                    for i, (q, name) in enumerate(queries)],
        "fieldConfig": {"overrides": [], "defaults": {
            "unit": unit, "min": 0, "noValue": "なし", "color": {"mode": "palette-classic" if line else "thresholds"},
            "thresholds": {"mode": "absolute", "steps": [{"value": v, "color": c} for v, c in steps]},
            "custom": {"fillOpacity": 10, "showPoints": "never", "lineWidth": 2} if line else {}}},
        "options": {"legend": {"displayMode": "list", "placement": "bottom", "showLegend": True}, "tooltip": {"mode": "multi", "sort": "desc"}}
        if line else {"reduceOptions": {"calcs": ["lastNotNull"], "values": False}, "colorMode": "background", "graphMode": "none", "textMode": "auto"},
    }


def board(uid, title, rows, since="now-30m"):
    """rows は [(問い, [パネル, …]), …]"""
    panels, y = [], 0
    for question, items in rows:
        panels.append({"id": len(panels) + 1, "type": "row", "title": question, "collapsed": False, "panels": [],
                       "gridPos": {"x": 0, "y": y, "w": 24, "h": 1}})
        y, x, height = y + 1, 0, 5 if any(i[0] == "graph" for i in items) else 4
        for item in items:
            if x + item[2] > 24:
                x, y = 0, y + height
            panels.append(panel(len(panels) + 1, x, y, height, *item))
            x += item[2]
        y += height
    return {"uid": uid, "title": title, "timezone": "browser", "schemaVersion": 41, "refresh": "10s", "editable": False,
            "time": {"from": since, "to": "now"}, "tags": ["shiosai"], "panels": panels, "templating": {"list": []}}


if __name__ == "__main__":
    for path in sorted((HERE / "boards").glob("*.py")):
        made = runpy.run_path(str(path), init_globals={"board": board})["BOARD"]
        (HERE / "dashboards" / f"{path.stem}.json").write_text(json.dumps(made, ensure_ascii=False, indent=1) + "\n")
        print(f"dashboards/{path.stem}.json：問い {sum(p['type'] == 'row' for p in made['panels'])}、パネル {sum(p['type'] != 'row' for p in made['panels'])}")
