"""Flink のジョブの様子を、JobManager の REST から読む

    job.py <ジョブの名前> busy [秒]       演算子ごとの、忙しさ・詰まり・1 秒の件数（指定した秒の平均）
    job.py <ジョブの名前> done <件数>     最初の演算子が、それだけ読み終わるまで待ち、かかった時間を出す
    job.py <ジョブの名前> checkpoints     チェックポイントの回数と、最後の一つ
"""
import contextlib
import json
import subprocess
import sys
import time
import urllib.request

K = ["kubectl", "--context", "kind-shiosai-a", "-n", "streaming"]
name, command, *args = sys.argv[1:]


@contextlib.contextmanager
def rest():
    """JobManager につなぎ、GET する関数を返す"""
    p = subprocess.Popen([*K, "port-forward", f"svc/{name}-rest", ":8081"], stdout=subprocess.PIPE, text=True)
    try:
        base = "http://127.0.0.1:" + p.stdout.readline().split("127.0.0.1:")[1].split()[0]
        yield lambda path: json.load(urllib.request.urlopen(base + path, timeout=30))
    finally:
        p.terminate()


def job(get):
    """動いているジョブの番号と、演算子の一覧"""
    j = get("/jobs/overview")["jobs"][0]["jid"]
    return j, get(f"/jobs/{j}")


def short(vertex):
    """演算子の名前。長いので、最初と最後だけにする"""
    parts = [p.split("[")[0].split(":")[-1].strip() for p in vertex["name"].split(" -> ") if "Committer" not in p]
    return parts[0] if len(parts) == 1 else f"{parts[0]} … {parts[-1]}"


def sums(get, j, vertex, metric, how="sum"):
    """サブタスクの合計。how が max なら、いちばん大きいもの。まだなければ 0"""
    found = get(f"/jobs/{j}/vertices/{vertex['id']}/subtasks/metrics?get={metric}&agg={how}")
    return 0.0 if not found or found[0][how] == "NaN" else float(found[0][how])


def busy(seconds=20):
    with rest() as get:
        j, d = job(get)
        while sums(get, j, d["vertices"][0], "numRecordsInPerSecond") < 1000:      # 読み始めるまで待つ
            time.sleep(1)
        time.sleep(10)
        total = {}
        for _ in range(int(seconds)):
            for v in d["vertices"]:
                values = [sums(get, j, v, m) for m in ("busyTimeMsPerSecond", "backPressuredTimeMsPerSecond", "numRecordsInPerSecond")]
                values.append(sums(get, j, v, "busyTimeMsPerSecond", "max"))
                total[v["id"]] = [a + b for a, b in zip(total.get(v["id"], [0, 0, 0, 0]), values)]
            time.sleep(1)
        for v in d["vertices"]:
            b, p, n, most = (x / int(seconds) for x in total[v["id"]])
            each = v["parallelism"] * 10
            print(f"{short(v)}（並列度 {v['parallelism']}）")
            print(f"  忙しい {b / each:3.0f}%、最も忙しい担当 {most / 10:3.0f}%、詰まって待つ {p / each:3.0f}%、1 秒に {n:,.0f} 件")


def done(count):
    """Kafka から読んだ件数は、最初の演算子に入った件数で見る"""
    with rest() as get:
        j, d = job(get)
        first = d["vertices"][0]
        while (n := sums(get, j, first, "numRecordsIn")) < int(count):
            time.sleep(1)
        seconds = time.time() - d["start-time"] / 1000
        print(f"{n:,.0f} 件を読み終えるまで {seconds:.0f} 秒（起動を含む）")


def checkpoints():
    with rest() as get:
        c = get(f"/jobs/{job(get)[0]}/checkpoints")
        last = c["latest"]["completed"]
        print(f"成功 {c['counts']['completed']} 回、失敗 {c['counts']['failed']} 回")
        if last:
            print(f"最後の一つ：{last['checkpointed_size'] / 1024:,.0f} KB、{last['end_to_end_duration']} ミリ秒、{last['external_path'].split('/')[2]}/…/{last['external_path'].split('/')[-1]}")


{"busy": busy, "done": done, "checkpoints": checkpoints}[command](*args)
