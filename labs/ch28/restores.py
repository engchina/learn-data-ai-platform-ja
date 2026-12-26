"""第28章：ジョブが壊れて、どこから再開したかを読む

    restores.py <ジョブの名前>
"""
import json
import subprocess
import sys
import urllib.request
from datetime import datetime

p = subprocess.Popen(["kubectl", "--context", "kind-shiosai-a", "-n", "streaming", "port-forward", f"svc/{sys.argv[1]}-rest", ":8081"],
                     stdout=subprocess.PIPE, text=True)
try:
    base = "http://127.0.0.1:" + p.stdout.readline().split("127.0.0.1:")[1].split()[0]
    get = lambda path: json.load(urllib.request.urlopen(base + path, timeout=30))
    clock = lambda ms: datetime.fromtimestamp(ms / 1000).strftime("%H:%M:%S")
    j = get("/jobs/overview")["jobs"][0]["jid"]
    for e in reversed(get(f"/jobs/{j}/exceptions")["exceptionHistory"]["entries"]):
        print(f"{clock(e['timestamp'])}　壊れた：{e['exceptionName'].split('.')[-1]}")
    c = get(f"/jobs/{j}/checkpoints")
    print(f"チェックポイント：成功 {c['counts']['completed']}、失敗 {c['counts']['failed']}、そこからの再開 {c['counts']['restored']} 回")
    if c["latest"]["restored"]:
        print(f"最後の再開：{clock(c['latest']['restored']['restore_timestamp'])}、{c['latest']['restored']['id']} 番から")
finally:
    p.terminate()
