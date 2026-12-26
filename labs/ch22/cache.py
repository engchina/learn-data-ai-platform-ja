"""第22章：古いデータを、メモリーから読むときと、ディスクから読むときで比べる

    cache.py <トピック> <件数>

ブローカーのファイルをメモリーに載せた状態と、追い出した状態で、同じ量を読む。
"""
import re
import subprocess
import sys

topic, records = sys.argv[1:]
KUBE = ["kubectl", "--context", "kind-shiosai-a", "-n", "kafka", "exec"]


def broker(number, script):
    return subprocess.run([*KUBE, f"shiosai-kafka-broker-{number}", "-c", "kafka", "--", "bash", "-c", script], capture_output=True, text=True, check=True).stdout


def io(number):
    """ブローカーのコンテナーが、ディスクから読んだバイト数"""
    return sum(int(n) for n in re.findall(r"rbytes=(\d+)", broker(number, "cat /sys/fs/cgroup/io.stat")))


def files(number, action):
    broker(number, f"for f in /var/lib/kafka/data-0/kafka-log{number}/{topic}-*/*.log; do {action}; done")


def read():
    text = subprocess.run([*KUBE, "deploy/kafka-client", "-c", "cli", "--", "bash", "-c", f'''
        umask 077; conf=$(mktemp); trap "rm -f $conf" EXIT
        {{ echo security.protocol=SASL_PLAINTEXT; echo sasl.mechanism=SCRAM-SHA-512
          echo "sasl.jaas.config=$(cat /users/admin/sasl.jaas.config)"; }} > $conf
        /opt/kafka/bin/kafka-consumer-perf-test.sh --topic {topic} --num-records {records} --group trial-cache-$RANDOM \\
          --bootstrap-server shiosai-kafka-kafka-bootstrap:9092 --command-config $conf'''], capture_output=True, text=True).stdout
    return float(text.strip().splitlines()[-1].split(",")[8]) * 1.048576  # 読む時間だけで割った速さ


for label, action in (("メモリーにある", "cat $f > /dev/null"), ("追い出した後", "sync $f; dd if=$f iflag=nocache count=0 status=none")):
    for number in range(3):
        files(number, action)
    before = sum(io(n) for n in range(3))
    speed = read()
    print(f"{label:<8} 読む速さ {speed:7,.0f} MB/秒　ディスクから読んだ量 {(sum(io(n) for n in range(3)) - before) / 1e6:7,.0f} MB")
