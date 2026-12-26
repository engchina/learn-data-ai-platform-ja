"""第20章：送っている最中にブローカーを止め、設定ごとに、欠けた数と重なった数を調べる

    faults.py lose      リーダーが、複製へ写す前に落ちる
    faults.py repeat    複製が 4 秒固まり、返事を待ちきれない送る側が、送り直す
"""
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = str(HERE.parent / "kafka" / "run.sh")
KUBE = ["kubectl", "--context", "kind-shiosai-a", "-n", "kafka"]
CASES = {
    "lose": [("acks=0", ["acks=0", "enable.idempotence=false"]),
             ("acks=1", ["acks=1", "enable.idempotence=false"]),
             ("acks=all", ["acks=all", "enable.idempotence=false"])],
    "repeat": [("冪等なし", ["acks=all", "enable.idempotence=false", "socket.timeout.ms=1500"]),
               ("冪等あり", ["acks=all", "enable.idempotence=true", "socket.timeout.ms=1500"])],
}


def out(*command):
    return subprocess.run(command, capture_output=True, text=True).stdout


def signal(name, brokers):
    """ブローカーの Java に合図を送る。STOP は固まらせる、CONT は続けさせる、KILL は落とす"""
    find = f'for p in /proc/[0-9]*; do grep -qa kafka.Kafka $p/cmdline && [ "$(cat $p/comm)" = java ] && kill -{name} ${{p#/proc/}}; done'
    jobs = [subprocess.Popen([*KUBE, "exec", f"shiosai-kafka-broker-{b}", "--", "bash", "-c", find], stderr=subprocess.DEVNULL) for b in brokers]
    [j.wait() for j in jobs]


def settled():
    """三台がそろい、複製がすべて追いつくまで待つ"""
    subprocess.run([*KUBE, "wait", "pod", "-l", "strimzi.io/pool-name=broker", "--for=condition=Ready", "--timeout=3m"], capture_output=True)
    while out(RUN, "kafka-topics", "--describe", "--under-replicated-partitions").strip():
        time.sleep(3)


def attempt(label, settings, topic):
    """一回試す。複製の二台が固まっていた秒数を返す"""
    settled()
    out(RUN, "kafka-topics", "--delete", "--topic", topic, "--if-exists")
    time.sleep(2)
    found = None
    while not found:                           # 落としたブローカーが戻るまで、作れないことがある
        out(RUN, "kafka-topics", "--create", "--topic", topic, "--partitions", "1", "--replication-factor", "3")
        found = re.search(r"Leader: (\d+)\s+Replicas: ([\d,]+)", out(RUN, "kafka-topics", "--describe", "--topic", topic))
    leader, replicas = found.groups()
    others = [b for b in replicas.split(",") if b != leader]
    sender = subprocess.Popen([RUN, str(HERE / "numbered.py"), "send", topic, "10000", *settings],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    sender.stdout.readline()                   # つながって、合図を待っている
    began = time.time()
    signal("STOP", others)                     # 複製の二台を固まらせる
    print("送る", file=sender.stdin, flush=True)
    if mode == "lose":
        time.sleep(1.8)
        signal("KILL", [leader])               # 写す前に、リーダーを落とす
    else:
        time.sleep(4)                          # 返事が来ないまま、待たせる
    signal("CONT", others)
    seconds = time.time() - began
    sender.wait()
    return seconds


mode = sys.argv[1]
for label, settings in CASES[mode]:
    topic = f"trial-{mode}-" + settings[0 if mode == "lose" else 1].replace("=", "-").replace(".", "-")
    # 長く固まると、ISR から外されて、別の実験になる（9 秒で外れる）。そのときは、やり直す
    while attempt(label, settings, topic) > 6.5:
        pass
    settled()
    print(f"{label:<9}{out(RUN, str(HERE / 'numbered.py'), 'count', topic).strip()}", flush=True)
