"""第27章：ジョブ view-history の様子を、JobManager の REST から読む

    watch.py read <件数>    それだけ読むまで待ち、時間とメモリーを出す。途中で壊れたら、理由を出す
    watch.py state          チェックポイントを一つ取り、状態の大きさと時間を出す
    watch.py rocksdb        RocksDB の数（キャッシュの当たり、書き出し、圧縮）
    watch.py history <数>   新しいチェックポイントを、その数だけ待って並べる
"""
import contextlib
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request

K = ["kubectl", "--context", "kind-shiosai-a", "-n", "streaming"]
MB = 1024 * 1024


@contextlib.contextmanager
def rest():
    p = subprocess.Popen([*K, "port-forward", "svc/view-history-rest", ":8081"], stdout=subprocess.PIPE, text=True)
    try:
        base = "http://127.0.0.1:" + p.stdout.readline().split("127.0.0.1:")[1].split()[0]

        def call(path, body=None):
            data = None if body is None else json.dumps(body).encode()
            r = urllib.request.Request(base + path, data, {"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(r, timeout=30))
        yield call
    finally:
        p.terminate()


def total(call, path, name, how="sum"):
    found = call(f"{path}?get={name}&agg={how}")
    return 0.0 if not found or found[0][how] == "NaN" else float(found[0][how])


def read(call, j, count):
    source = call(f"/jobs/{j}")["vertices"][0]["id"]
    seen, start, n = 0, None, 0
    while n < int(count):
        time.sleep(1)
        errors = call(f"/jobs/{j}/exceptions")["exceptionHistory"]["entries"]
        if errors:
            print(f"{seen:,.0f} 件まで読んで、壊れた：{errors[0]['exceptionName']}")
            print("  " + (errors[0]["stacktrace"].splitlines()[0])[:150])
            return
        n = total(call, f"/jobs/{j}/vertices/{source}/subtasks/metrics", "numRecordsIn")
        if n and start is None:
            start = time.time(), n
        seen = max(n, seen)
    passed = time.time() - start[0]
    m = {k: total(call, "/taskmanagers/metrics", f"Status.JVM.{k}") for k in ("Memory.Heap.Used", "Memory.Heap.Max", "GarbageCollector.All.Time")}
    managed = total(call, "/taskmanagers/metrics", "Status.Flink.Memory.Managed.Total")
    print(f"{n:,.0f} 件を {passed:.0f} 秒で読んだ（1 秒に {(n - start[1]) / passed:,.0f} 件）")
    print(f"  ヒープ {m['Memory.Heap.Used'] / MB:,.0f} / {m['Memory.Heap.Max'] / MB:,.0f} MB、管理メモリー {managed / MB:,.0f} MB、ごみ集めの時間 {m['GarbageCollector.All.Time'] / 1000:.1f} 秒")


def show(c):
    return (f"#{c['id']}　状態 {c['state_size'] / MB:7,.1f} MB、送った分 {c['checkpointed_size'] / MB:7,.1f} MB、"
            f"{c['end_to_end_duration'] / 1000:5.1f} 秒" + ("（整列しない）" if c["checkpoint_type"].startswith("UNALIGNED") else "") + ("" if c["status"] == "COMPLETED" else f"（{c['status']}）"))


def state(call, j):
    ticket = call(f"/jobs/{j}/checkpoints", {})["request-id"]
    while (r := call(f"/jobs/{j}/checkpoints/{ticket}"))["status"]["id"] != "COMPLETED":
        time.sleep(1)
    if "failure-cause" in r["operation"]:
        print("失敗：" + r["operation"]["failure-cause"]["class"])
        return
    print(show(call(f"/jobs/{j}/checkpoints/details/{r['operation']['checkpointId']}")))


def history(call, j, count):
    known = {c["id"] for c in call(f"/jobs/{j}/checkpoints")["history"]}
    left = int(count)
    while left:
        for c in reversed(call(f"/jobs/{j}/checkpoints")["history"]):
            if c["id"] not in known and c["status"] != "IN_PROGRESS" and left:
                known.add(c["id"])
                left -= 1
                print(show(call(f"/jobs/{j}/checkpoints/details/{c['id']}")), flush=True)
        time.sleep(1)


def rocksdb(call, j):
    keyed = call(f"/jobs/{j}")["vertices"][1]["id"]
    path = f"/jobs/{j}/vertices/{keyed}/subtasks/metrics"
    names = [m["id"] for m in call(path) if "rocksdb" in m["id"].lower()]
    get = lambda end: sum(total(call, path, n) for n in names if n.endswith(end))
    hit, miss = get("block_cache_hit"), get("block_cache_miss")
    print(f"  キャッシュの当たり {hit / max(hit + miss, 1):.1%}（{hit + miss:,.0f} 回のうち）")
    print(f"  書いた {get('bytes_written') / MB:,.0f} MB、圧縮で書き直した {get('compact_write_bytes') / MB:,.0f} MB、いまのファイル {get('live-sst-files-size') / MB:,.0f} MB")
    print(f"  書き込みを待たせた {get('stall_micros') / 1e6:.1f} 秒")


if __name__ == "__main__":
    command, *args = sys.argv[1:]
    with rest() as call:
        for _ in range(60):
            try:
                j = call("/jobs/overview")["jobs"][0]["jid"]
                break
            except (IndexError, urllib.error.URLError):
                time.sleep(1)
        {"read": read, "state": state, "rocksdb": rocksdb, "history": history}[command](call, j, *args)
