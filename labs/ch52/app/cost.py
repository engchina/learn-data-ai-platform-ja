"""測った値に単価を掛けて、費用を割り振る（第52章）

    cost.py serve            1 分ごとに計算し、Prometheus に見せる
    cost.py total            一か月の費用と、割り振れた分、割り振れない分
    cost.py teams            部署ごと
    cost.py datasets [数]    表とトピックごと。高い順
    cost.py parts [数]       共通の部品の内訳
    cost.py files <表>       表のファイルを、データと管理の情報に分けて数える
"""
import collections
import http.server
import json
import sys
import threading
import time
from pathlib import Path

import collect

HERE = Path(__file__).parent
RATE, OWNER = (json.loads((HERE / f"{n}.json").read_text()) for n in ("rates", "owners"))
HOURS = RATE["hours_per_month"]
COMMON, IDLE, NOBODY = "共通", "空き", "持ち主がない"
LAST = Path("/tmp/last.json")          # いちばん新しい計算の結果
KINDS = ("計算", "保存", "通信")


def compute(cpu, memory, hours=HOURS):
    """コアと GB を、その時間だけ使う費用"""
    return (cpu * RATE["cpu_core_hour"] + memory * RATE["memory_gb_hour"]) * hours


def split():
    """[(部署, データセット, 種類, 一か月の円), …] を返す"""
    rows = []
    machine, pods = collect.pods()
    # 1. いつも動いている Pod。予約と、使った量の、大きいほうを払う
    for p in (p for p in pods if not p["batch"]):
        job = p["app"] if p["namespace"] == "streaming" else ""       # Flink のジョブの Pod だけに、ジョブの名前が付く
        team = OWNER["jobs"].get(job, NOBODY) if job else OWNER["namespaces"].get(p["namespace"], COMMON)
        rows.append((team, f"ジョブ {job}" if job else p["namespace"], "計算",
                     compute(max(p["cpu"], p["cpu_used"]), max(p["memory"], p["memory_used"]))))
    # 2. 毎朝の集計。測った一回分（jobs.json）を、一か月の回数だけ
    jobs = json.loads((HERE / "jobs.json").read_text()) if (HERE / "jobs.json").exists() else {}
    for name, used in jobs.items():
        rows.append((table_owner("mart." + name), "mart." + name, "計算",
                     compute(used["core_seconds"], used["gb_seconds"], RATE["runs_per_month"] / 3600)))
    rows.append((IDLE, "計算機の空き", "計算", compute(machine["cpu"], machine["memory"]) - sum(r[3] for r in rows)))
    # 3. RustFS にあるもの。置いてあるだけ払う
    live = collect.flink_jobs()             # 状態の置き場所には、ジョブの番号しか書かれていない
    sizes = collections.Counter()
    for bucket, key, size in collect.objects():
        sizes[place(bucket, key, live)] += size / collect.GB
    rows += [(team, name, "保存", gb * RATE["object_gb_month"]) for (team, name), gb in sizes.items()]
    # 4. 予約したディスク。Kafka のブローカーの分は、トピックの大きさで分ける。RustFS の分は、3 で数えた
    topics, brokers = collect.topics(), 0
    for space, name, gb in collect.disks():
        if "broker" in name:
            brokers += gb
        elif name != "rustfs-data":
            rows.append((OWNER["namespaces"].get(space, COMMON), space, "保存", gb * RATE["disk_gb_month"]))
    for topic, t in topics.items():
        team = OWNER["topics"].get(topic, COMMON if topic.startswith("__") else NOBODY)
        rows.append((team, f"トピック {topic}", "保存", t["disk"] * RATE["disk_gb_month"]))
        rows.append((team, f"トピック {topic}", "通信", t["zone"] * HOURS * RATE["cross_zone_gb"]))
        brokers -= t["disk"]
    rows.append((IDLE, "Kafka のディスクの空き", "保存", brokers * RATE["disk_gb_month"]))
    return rows, machine, pods


def table_owner(table):
    return OWNER["tables"].get(table) or OWNER["datasets"].get(table.removeprefix("mart.") if table.startswith("mart.") else "", NOBODY)


def place(bucket, key, live):
    """オブジェクトの置き場所から、（部署, データセット）を決める"""
    parts = key.split("/")
    if bucket == "shiosai-lake" and len(parts) > 3:
        table = ".".join(parts[1:3])
        return table_owner(table), table
    if bucket == "shiosai-flink":            # checkpoints/<ジョブの番号>/…、savepoints/savepoint-<番号の頭 6 文字>-…
        mark = parts[1].removeprefix("savepoint-")[:6] if len(parts) > 1 else "?"
        job = next((name for number, name in live.items() if number.startswith(mark)), None)
        return (OWNER["jobs"].get(job, NOBODY), f"ジョブ {job}") if job else (NOBODY, "止めたジョブの状態")
    return OWNER["buckets"].get(bucket, NOBODY), f"バケット {bucket}"


def total(rows, *columns):
    """指定した列でまとめて、種類ごとに足す"""
    out = collections.defaultdict(lambda: dict.fromkeys(KINDS, 0))
    for r in rows:
        out[tuple(r[c] for c in columns)][r[2]] += r[3]
    return sorted(out.items(), key=lambda x: -sum(x[1].values()))


def show(rows):
    print("     計算      保存     通信        合計  （円／月）")
    for name, k in rows:
        print(f"{k['計算']:>9,.0f}{k['保存']:>10,.2f}{k['通信']:>9,.2f}{sum(k.values()):>12,.2f}  {'　'.join(name)}")


def metrics():
    rows, machine, pods = split()
    LAST.write_text(json.dumps(rows, ensure_ascii=False))
    quote = lambda **labels: ",".join(f'{k}="{v}"' for k, v in labels.items())  # noqa: E731
    lines = [f"cost_month_yen{{{quote(team=t, dataset=d, kind=k)}}} {yen}" for (t, d), kinds in total(rows, 0, 1) for k, yen in kinds.items() if yen]
    lines += [f'cost_machine{{resource="{r}"}} {v}' for r, v in machine.items()]
    for p in pods:
        for r in ("cpu", "memory"):
            who = quote(resource=r, exported_namespace=p["namespace"], exported_pod=p["pod"])
            lines += [f"cost_pod_requested{{{who}}} {p[r]}", f"cost_pod_used{{{who}}} {p[r + '_used']}"]
    return "\n".join(lines) + "\n"


def serve():
    page = {"text": ""}

    def refresh():
        while True:
            try:
                page["text"] = metrics()
            except Exception as e:      # 一つに聞けなくても、次の回でやり直す
                print(f"計算できませんでした：{type(e).__name__} {e}", flush=True)
            time.sleep(60)

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if page["text"] else 503)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.end_headers()
            self.wfile.write(page["text"].encode())

        def log_message(self, *_):
            pass

    threading.Thread(target=refresh, daemon=True).start()
    http.server.ThreadingHTTPServer(("", 8000), Handler).serve_forever()


if __name__ == "__main__":
    what, *more = sys.argv[1:] or ["total"]
    if what == "serve":
        serve()
    elif what == "files":
        found = collections.defaultdict(list)
        for bucket, key, size in collect.objects():
            if bucket == "shiosai-lake" and f"/{more[0].replace('.', '/')}/" in f"/{key}":
                found["管理の情報" if "/metadata/" in key else "データ"].append(size)
        for kind, sizes in sorted(found.items()):
            print(f"{len(sizes):>6,} 個{sum(sizes) / 2**20:>9,.2f} MB{sum(sizes) / collect.GB * RATE['object_gb_month']:>9.4f} 円／月  {kind}")
        sys.exit()
    else:                                   # 三つの表が同じ時点になるように、計算の結果を読む
        rows = json.loads(LAST.read_text())
    if what == "total":
        name = lambda t: t if t in (COMMON, IDLE, NOBODY) else "部署に割り振れた分"  # noqa: E731
        show(total([(name(r[0]), *r[1:]) for r in rows], 0) + total([("全体", *r[1:]) for r in rows], 0))
    elif what == "teams":
        show(total([r for r in rows if r[0] not in (IDLE, NOBODY)], 0))
    elif what in ("datasets", "parts"):
        show(total([r for r in rows if (r[0] == COMMON if what == "parts" else r[0] not in (IDLE, COMMON))], 0, 1)[:int((more or [20])[0])])
