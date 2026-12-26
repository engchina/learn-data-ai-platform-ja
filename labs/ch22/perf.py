"""第22章：本物のクリックを流し、処理量と、届くまでの時間を測る

    perf.py <名前> <1 秒の MB。max は、出せるだけ> [送る側の設定…]

付いてくる kafka-producer-perf-test を 3 回動かし、まん中の回を選ぶ（速さを決めたときは p99、出せるだけのときは処理量で並べる）。
つなぎ始めは遅いので、はじめの分は数えない。結果は results.json に足す。
"""
import json
import re
import subprocess
import sys
from pathlib import Path


def pad(text, size):
    """日本語を 2 文字分と数えて、右を空白で埋める"""
    return text + " " * (size - sum(2 if ord(c) > 0x2E7F else 1 for c in text))


name, megabytes, *settings = sys.argv[1:]
KUBE = ["kubectl", "--context", "kind-shiosai-a", "-n", "kafka", "exec", "deploy/kafka-client", "-c", "cli", "--"]
SIZE = 167                                        # クリック 1 件の平均の大きさ
rate = -1 if megabytes == "max" else int(float(megabytes) * 1e6 / SIZE)
warmup = 1_500_000 if rate < 0 else rate * 5      # 数えない分（速さを決めたときは 5 秒）
records = warmup + (6_000_000 if rate < 0 else rate * 15)
runs = []
for _ in range(3):
    text = subprocess.run([*KUBE, "bash", "-c", f'''
        umask 077; conf=$(mktemp); trap "rm -f $conf" EXIT
        {{ echo security.protocol=SASL_PLAINTEXT; echo sasl.mechanism=SCRAM-SHA-512
          echo "sasl.jaas.config=$(cat /users/admin/sasl.jaas.config)"; }} > $conf
        KAFKA_HEAP_OPTS=-Xmx512m /opt/kafka/bin/kafka-producer-perf-test.sh --topic trial-perf --num-records {records} --warmup-records {warmup} \\
          --payload-file /tmp/clicks.jsonl --throughput {rate} --print-metrics --command-config $conf \\
          --bootstrap-server shiosai-kafka-kafka-bootstrap:9092 --command-property {" ".join(settings) or "acks=all"}'''],
        capture_output=True, text=True)
    last = [line for line in text.stdout.splitlines() if "steady state records" in line]
    if not last:
        raise SystemExit(text.stdout[-800:] + text.stderr[-800:])
    per_second = float(re.search(r"([\d.]+) records/sec", last[-1])[1])
    p50, p99 = (int(re.search(rf"([\d.]+) ms {p}th", last[-1])[1]) for p in (50, 99))
    shrink = float(re.search(r"producer-metrics:compression-rate-avg\S*\s*:\s*([\d.]+)", text.stdout)[1])
    runs.append({"mb": round(per_second * SIZE / 1e6, 1), "p50": p50, "p99": p99, "size": round(shrink * 100)})
middle = sorted(runs, key=lambda r: r["mb"] if rate < 0 else r["p99"])[1]
print(f"{pad(name, 16)}{megabytes:>5}{middle['mb']:9.1f}{middle['p50']:8}{middle['p99']:8}{middle['size']:7}%", flush=True)
path = Path(__file__).with_name("results.json")
results = json.loads(path.read_text()) if path.exists() else {}
results[f"{name}|{megabytes}"] = {**middle, "runs": runs, "settings": settings}
path.write_text(json.dumps(results, ensure_ascii=False, indent=1))
