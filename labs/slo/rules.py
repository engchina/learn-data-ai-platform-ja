"""SLO から、Prometheus の規則を作る（第50章）

    rules.py [--scale N]     N で割って、窓を縮める。30 日の代わりに、数分で試すため
    rules.py --orders        「注文が来ない」の規則も足す（第51章）
"""
import sys

SCALE = int(sys.argv[2]) if "--scale" in sys.argv else 1
SLOS = {      # 名前：（目標、だめだった数、全部の数）
    # 全部の数は、受け付けた注文で数える。画面に届いた注文で数えると、流れが止まったとき、悪い注文が 0 件になる
    "freshness": (0.99, 'clamp_min(sum(rate(shiosai_orders_total[{w}])) - sum(rate(shiosai_order_visible_seconds_bucket{{le="5.0"}}[{w}])), 0)',
                  "sum(rate(shiosai_orders_total[{w}]))"),
    "correctness": (0.999, 'sum(rate(shiosai_gmv_checks_total{{result="ng"}}[{w}])) or vector(0)', "sum(rate(shiosai_gmv_checks_total[{w}]))"),
}
# （重さ、長い窓、短い窓、使う速さ、2 時間などで使う許容量）。Google の SRE workbook の表から
BURNS = [("page", "1h", "5m", 14.4, "2%"), ("page", "6h", "30m", 6, "5%"), ("ticket", "3d", "6h", 1, "10%")]
SECONDS = {"m": 60, "h": 3600, "d": 86400}
RUNBOOK = {"freshness": "labs/slo/oncall/runbook.md の「遅い」", "correctness": "labs/slo/oncall/runbook.md の「合わない」"}


def window(text):
    return f"{int(text[:-1]) * SECONDS[text[-1]] // SCALE}s" if SCALE > 1 else text


def main():
    out = ["# rules.py で作った。直接は直さない", "groups:"]
    for slo, (goal, bad, total) in SLOS.items():
        out += [f"  - name: slo-{slo}", "    interval: 5s" if SCALE > 1 else "    interval: 30s", "    rules:"]
        for w in sorted({w for b in BURNS for w in b[1:3]}, key=lambda w: int(w[:-1]) * SECONDS[w[-1]]):
            out += [f"      - record: slo:burn:{w}", f"        labels: {{slo: {slo}}}",
                    f"        expr: (({bad.format(w=window(w))}) / ({total.format(w=window(w))})) / {1 - goal:.4g}"]
        for severity, long, short, speed, used in BURNS:
            out += [f"      - alert: {slo}-{long}", f"        labels: {{severity: {severity}, slo: {slo}}}",
                    f'        expr: slo:burn:{long}{{slo="{slo}"}} > {speed} and slo:burn:{short}{{slo="{slo}"}} > {speed}',
                    "        annotations:",
                    f"          summary: {'流通総額の画面が遅い' if slo == 'freshness' else '流通総額が合わない'}。許容量を {{{{ $value | printf \"%.1f\" }}}} 倍の速さで使っている",
                    f"          runbook: {RUNBOOK[slo]}"]
    out += ["  - name: slo-watch", "    rules:", "      - alert: 照合が止まっている", "        labels: {severity: page}",
            f"        expr: absent(rate(shiosai_gmv_checks_total[{window('5m')}]) > 0)", f"        for: {window('5m')}",
            "        annotations: {summary: 照合の結果が届いていない。SLO を測れていない, runbook: labs/slo/oncall/runbook.md の「測れない」}"]
    if "--orders" in sys.argv:      # 注文が 0 件だと、割合は計算できず、上の規則は鳴らない
        out += ["      - alert: 注文が来ない", "        labels: {severity: page}",
                "        expr: (sum(rate(shiosai_orders_total[2m])) or vector(0)) < 0.2", "        for: 1m",
                "        annotations: {summary: 受け付けた注文が、ほとんどない, runbook: labs/slo/oncall/runbook.md の「注文が来ない」}"]
    print("\n".join(out))


main()
