"""第30章：SQL の受付（gateway）に、SQL を送る

    gw.py <ファイル.sql か SQL>…          順に動かし、結果を表にする
    gw.py watch <秒> <方式>…             同じ問い合わせを、方式の表へ順に繰り返し、数字の古さと、返るまでの時間を測る
    gw.py states <はじめの日> <おわりの日> <方式>…  状態ごとの注文の数を、演習データから求めた答えと並べる
    gw.py files <方式>…                  いまのファイルの数と大きさ
"""
import contextlib
import datetime
import json
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "monitoring"))
from ask import table  # noqa: E402

TABLES = {
    "Iceberg": "shiosai.market.orders_now",
    "Paimon": "paimon.market.orders_now",
    "Fluss": "fluss.market.orders_now_fluss /*+ OPTIONS('client.scanner.kv.batch-strategy' = 'server-scan') */",
    "Flussのレイク側": "shiosai.market.orders_now_fluss",
    "Iceberg（選んでから）": "shiosai.market.orders_now_fixed",
}


@contextlib.contextmanager
def gateway():
    p = subprocess.Popen(["kubectl", "--context", "kind-shiosai-a", "-n", "streaming", "port-forward", "deploy/gateway", ":8083"],
                         stdout=subprocess.PIPE, text=True)
    base = "http://127.0.0.1:" + p.stdout.readline().split("127.0.0.1:")[1].split()[0]
    # 残りの出力を読み捨てる。ためたままにすると、つなぐたびに 1 行ずつ増え、いっぱいになった所で止まる
    threading.Thread(target=lambda: [None for _ in p.stdout], daemon=True).start()

    def call(path, body=None, method=None):
        r = urllib.request.Request(base + path, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"}, method=method)
        try:
            return json.load(urllib.request.urlopen(r, timeout=300))
        except urllib.error.HTTPError as e:
            lines = [x for x in "\n".join(json.load(e)["errors"]).splitlines() if x.startswith(("Caused by", "org.", "java."))]
            raise RuntimeError(lines[-1][:400] if lines else str(e)) from None
    try:
        session = "/v1/sessions/" + call("/v1/sessions", {})["sessionHandle"]
    except Exception:
        p.terminate()
        raise

    def sql(statement):
        op = session + "/operations/" + call(session + "/statements", {"statement": statement})["operationHandle"]
        path, columns, rows = op + "/result/0?rowFormat=JSON", [], []
        while path:
            r = call(path)
            if r["resultType"] == "NOT_READY":
                time.sleep(0.05)
                continue
            columns = [c["name"] for c in r["results"]["columns"]]
            rows += [x["fields"] for x in r["results"]["data"]]
            path = r.get("nextResultUri")
        call(op + "/close", method="DELETE")
        return columns, rows
    try:
        yield sql
    finally:
        with contextlib.suppress(Exception):
            call(session, method="DELETE")
        p.terminate()


def split(text):
    lines = [x for x in text.splitlines() if not x.lstrip().startswith("--")]
    return [s.strip() for s in ("\n".join(lines) + "\n").split(";\n") if s.strip()]


def watch(sql, seconds, names):
    sql("SET 'execution.runtime-mode' = 'batch'")
    end, seen = time.time() + seconds, {name: [] for name in names}
    while time.time() < end:
        for name in names:
            source = TABLES[name]
            began = time.time()
            try:
                _, rows = sql(f"SELECT type, COUNT(*), MAX(kafka_time) FROM {source} GROUP BY type")
            except RuntimeError as e:
                if not seen[name]:
                    print(f"{name}：まだ読めない（{e}）"[:200], flush=True)
                continue
            now = time.time()
            if rows:
                newest = max(datetime.datetime.fromisoformat((r[2] + ('' if '.' in r[2] else '.') + '000000')[:26]).replace(tzinfo=datetime.timezone.utc).timestamp() for r in rows)
                seen[name].append((now - newest, now - began))
    out = [["方式", "回数", "数字の古さ（中央）", "いちばん古い", "返るまで（中央）"]]
    for name, v in seen.items():
        if v:
            out.append([name, str(len(v)), f"{statistics.median(a for a, _ in v):.1f} 秒", f"{max(a for a, _ in v):.1f} 秒", f"{statistics.median(b for _, b in v):.1f} 秒"])
    table(out)


def states(sql, first, last, names):
    sql("SET 'execution.runtime-mode' = 'batch'")
    newest, day = {}, datetime.date.fromisoformat(first)
    while day <= datetime.date.fromisoformat(last):
        with open(Path(__file__).parents[2] / f"data/out/medium/order_events/{day}.jsonl") as f:
            for r in map(json.loads, f):
                if r["order_id"] not in newest or r["event_time"] >= newest[r["order_id"]][0]:
                    newest[r["order_id"]] = (r["event_time"], r["type"])
        day += datetime.timedelta(1)
    kinds = ["placed", "paid", "cancelled"]
    answer = [t for _, t in newest.values()]
    out = [["", *kinds, "合計"], ["答え", *(f"{answer.count(k):,}" for k in kinds), f"{len(answer):,}"]]
    for name in names:
        n = {k: int(v) for k, v in sql(f"SELECT type, COUNT(*) FROM {TABLES[name]} GROUP BY type")[1]}
        out.append([name, *(f"{n.get(k, 0):,}" for k in kinds), f"{sum(n.values()):,}"])
    table(out)


def files(sql, names):
    sql("SET 'execution.runtime-mode' = 'batch'")
    out = [["方式", "種類", "ファイル", "大きさ"]]
    for name in names:
        catalog, db, t = TABLES[name].split()[0].split(".")
        if catalog == "paimon":
            query = f"SELECT 'データ', COUNT(*), SUM(file_size_in_bytes) FROM paimon.{db}.`{t}$files`"
        else:
            query = f"SELECT CASE content WHEN 0 THEN 'データ' WHEN 1 THEN '消す位置' ELSE '消すキー' END, COUNT(*), SUM(file_size_in_bytes) FROM {catalog}.{db}.`{t}$files` GROUP BY content"
        out += [[name, k, f"{int(n):,}", f"{int(b) / 1e6:.1f} MB"] for k, n, b in sorted(sql(query)[1])]
    table(out)


with gateway() as run:
    if sys.argv[1] == "watch":
        watch(run, float(sys.argv[2]), sys.argv[3:])
    elif sys.argv[1] == "states":
        states(run, sys.argv[2], sys.argv[3], sys.argv[4:])
    elif sys.argv[1] == "files":
        files(run, sys.argv[2:])
    else:
        for a in sys.argv[1:]:
            for s in split(Path(a).read_text() if a.endswith(".sql") else a):
                began = time.time()
                columns, rows = run(s)
                first = " ".join(s.split())[:60]
                if columns in (["result"], ["job id"]):
                    print(f"済み：{first}")
                else:
                    table([columns] + [["" if x is None else str(x) for x in r] for r in rows])
                    print(f"（{time.time() - began:.1f} 秒）")
