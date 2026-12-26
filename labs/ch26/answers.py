"""第26章：終わったジョブの数（アキュムレーター）を、演習データに埋め込んだ正解と比べる"""
import json
import subprocess
import urllib.request

K = ["kubectl", "--context", "kind-shiosai-a", "-n", "streaming"]
p = subprocess.Popen([*K, "port-forward", "svc/clicks-trial-rest", ":8081"], stdout=subprocess.PIPE, text=True)
try:
    base = "http://127.0.0.1:" + p.stdout.readline().split("127.0.0.1:")[1].split()[0]
    get = lambda path: json.load(urllib.request.urlopen(base + path, timeout=30))
    job = get("/jobs/overview")["jobs"][0]
    found = {a["name"]: int(a["value"]) for a in get(f"/jobs/{job['jid']}/accumulators")["user-task-accumulators"]}
finally:
    p.terminate()
answers = json.load(open("data/out/medium/answers.json"))
c = answers["clicks"]
print(f"かかった時間：{job['duration'] / 1000:.0f} 秒")
for label, name, right in (("重複を除いた件数", "unique", c["unique"]), ("二度目に届いた件数", "duplicates", c["duplicates"]),
                           ("1 分以上遅れた件数", "late-1min", c["late"]["at_least_1min"]),
                           ("間に合わず使わなかった件数", "too-late", None), ("放棄されたかご", "abandoned", answers["carts"]["abandoned_30min"])):
    n = found.get(name, 0)
    print(f"  {label}：{n:,}" + ("" if right is None else "（正解と同じ）" if n == right else f"（正解は {right:,}、差 {n - right:+,}）"))
